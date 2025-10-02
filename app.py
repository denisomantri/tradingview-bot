# app.py
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel, ValidationError
from typing import Optional, Union
import hashlib, hmac, json

from config import RISK_PCT, WEBHOOK_SECRET
from store import init_db, SessionLocal, TradeLog
from executor import make_exchange, fetch_balance_usdt, close_if_opposite, open_with_sl_tp
from risk import position_size_usdt
from notify import tg_send

app = FastAPI(title="TradingView Webhook Bot")
init_db()
exchange = make_exchange()


# ======== Models ========
class TvSignal(BaseModel):
    aksi: str
    aset: str
    tf: Optional[str] = None
    px: Optional[Union[float, str]] = None
    ts: Optional[str] = None
    bar: Optional[str] = None
    sl: Optional[float] = None
    tp: Optional[float] = None


# ======== Utils ========
def verify_signature(secret: str, raw_body: bytes, signature: str) -> bool:
    mac = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(mac, signature)


def parse_json_body(raw: bytes) -> dict:
    """
    TradingView kadang kirim Content-Type text/plain.
    Di sini kita tetap coba decode JSON.
    """
    try:
        txt = raw.decode(errors="ignore").strip()
        # handle kemungkinan body berisi JSON dengan trailing whitespace
        return json.loads(txt)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Bad JSON payload: {e}")


def to_float_maybe(x: Optional[Union[str, float]]) -> Optional[float]:
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip().lower()
    if s in ("", "na", "null", "none"):
        return None
    try:
        return float(s)
    except Exception:
        return None


# ======== Health ========
@app.get("/")
def root():
    return {"ok": True, "name": "TradingView Webhook Bot"}

@app.get("/ping")
def ping():
    return {"pong": True}


# ======== Webhook ========
@app.post("/webhook/tradingview")
async def tradingview_webhook(request: Request):
    # --- read raw for HMAC ---
    raw = await request.body()

    # --- optional HMAC verify ---
    if WEBHOOK_SECRET:
        sig = request.headers.get("x-tv-sign")
        if not sig or not verify_signature(WEBHOOK_SECRET, raw, sig):
            raise HTTPException(status_code=401, detail="Invalid signature")

    # --- parse JSON ---
    data = parse_json_body(raw)
    try:
        sigm = TvSignal(**data)
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"Schema invalid: {e}")

    # --- idempotency key ---
    signal_id = f"{sigm.aset}-{sigm.bar}-{sigm.aksi}"
    db = SessionLocal()
    try:
        existed = db.query(TradeLog).filter(TradeLog.signal_id == signal_id).first()
        if existed:
            return {"status": "ok", "message": "duplicate ignored"}

        symbol = sigm.aset  # e.g. BTCUSDT
        aksi = sigm.aksi.upper().strip()  # BUY / SELL

        # --- resolve entry price ---
        entry = to_float_maybe(sigm.px)
        if entry is None:
            ticker = exchange.fetch_ticker(symbol)
            entry = float(ticker["last"])

        # --- compute SL/TP if missing (default example) ---
        if sigm.sl is None:
            sl_px = entry * (0.993 if aksi == "BUY" else 1.007)  # ~0.7%
        else:
            sl_px = float(sigm.sl)

        if sigm.tp is None:
            tp_px = entry * (1.019 if aksi == "BUY" else 0.981)  # ~1.9%
        else:
            tp_px = float(sigm.tp)

        # --- risk sizing ---
        balance = fetch_balance_usdt(exchange)
        qty = position_size_usdt(balance, RISK_PCT, entry, sl_px)
        if qty <= 0:
            raise HTTPException(status_code=400, detail="Qty=0 (check SL/entry/risk)")

        # --- reversal logic ---
        side_to_open = "LONG" if aksi == "BUY" else "SHORT"
        try:
            close_if_opposite(exchange, symbol, side_to_open)
        except Exception as e:
            # lanjut tetap entry; penutupan mungkin tidak perlu jika memang tak ada posisi lawan
            print(f"[reversal] warn: {e}")

        # --- execute entry + OCO-like SL/TP market ---
        order_entry = open_with_sl_tp(exchange, symbol, side_to_open, qty, entry, sl_px, tp_px)

        # --- persist log ---
        log = TradeLog(
            signal_id=signal_id,
            aksi=aksi,
            aset=sigm.aset,
            entry_px=entry,
            sl=sl_px,
            tp=tp_px,
            qty=qty,
            note="opened",
        )
        db.add(log)
        db.commit()

        # --- notify ---
        msg = (
            f"✅ POSISI BARU DIBUKA\n"
            f"<b>{side_to_open} {sigm.aset}</b> @ {round(entry, 2)}\n"
            f"TP: {round(tp_px, 2)} | SL: {round(sl_px, 2)}\n"
            f"Risk: {RISK_PCT}% | Qty: {round(qty, 6)}"
        )
        tg_send(msg)

        return {"status": "ok", "order": order_entry}
    finally:
        db.close()
