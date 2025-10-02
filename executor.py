import ccxt
from config import BINANCE_API_KEY, BINANCE_API_SECRET, TESTNET

def make_exchange():
    exchange = ccxt.binanceusdm({
        "apiKey": BINANCE_API_KEY,
        "secret": BINANCE_API_SECRET,
        "enableRateLimit": True,
        "options": {"defaultType": "future"},
    })
    if TESTNET:
        exchange.set_sandbox_mode(True)
    return exchange

def fetch_balance_usdt(exchange):
    bal = exchange.fetch_balance()
    total = bal["total"].get("USDT", 0)
    return float(total)

def fetch_position(exchange, symbol):
    positions = exchange.fetch_positions([symbol])
    for p in positions:
        if p.get("symbol") == symbol:
            return p
    return None

def close_if_opposite(exchange, symbol, side_to_open):
    """
    Jika ada posisi berlawanan (mis. ada SHORT saat mau buka LONG), tutup dulu.
    """
    pos = fetch_position(exchange, symbol)
    if not pos or float(pos.get("contracts", 0)) == 0:
        return None

    side = "buy" if float(pos["contracts"]) < 0 else "sell"  # kontrak negatif = short
    amt = abs(float(pos["contracts"]))
    # Market order untuk menutup
    return exchange.create_order(symbol, "market", side, amt)

def open_with_sl_tp(exchange, symbol, side, qty, entry_px, sl_px, tp_px):
    """
    Eksekusi market + tempatkan SL/TP (futures: gunakan order stop-market & take-profit-market)
    """
    # 1) Entry
    order_entry = exchange.create_order(symbol, "market", "buy" if side=="LONG" else "sell", qty)

    # 2) Stop Loss
    params_sl = {"stopPrice": sl_px, "reduceOnly": True}
    exchange.create_order(symbol, "stop_market", "sell" if side=="LONG" else "buy", qty, params=params_sl)

    # 3) Take Profit
    params_tp = {"stopPrice": tp_px, "reduceOnly": True}
    exchange.create_order(symbol, "take_profit_market", "sell" if side=="LONG" else "buy", qty, params=params_tp)

    return order_entry
