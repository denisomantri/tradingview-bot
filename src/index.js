export default {
  async fetch(req, env) {
    // hanya terima POST JSON
    if (req.method !== "POST") return new Response("Method Not Allowed", { status: 405 });
    const ct = req.headers.get("content-type") || "";
    if (!ct.includes("application/json")) return new Response("Unsupported Media Type", { status: 415 });

    // ambil raw body
    const body = await req.arrayBuffer();

    // HMAC-SHA256(raw body, secret)
    const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(env.WEBHOOK_SECRET), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
    const sigBuf = await crypto.subtle.sign("HMAC", key, body);
    const sigHex = [...new Uint8Array(sigBuf)].map((b) => b.toString(16).padStart(2, "0")).join("");

    // teruskan ke FastAPI di VPS kamu
    const upstream = "https://<DOMAIN_ATAU_IP_VPS_KAMU>/webhook/tradingview"; // ganti ini
    const resp = await fetch(upstream, {
      method: "POST",
      headers: { "content-type": "application/json", "x-tv-sign": sigHex },
      body,
    });

    // balas apa adanya ke TradingView
    return new Response(await resp.text(), { status: resp.status, headers: { "content-type": "application/json" } });
  },
};
