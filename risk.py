def position_size_usdt(account_balance_usdt: float, risk_pct: float, entry: float, stop: float):
    """
    Returns qty (in base asset, e.g., BTC) given 1% risk of balance with stop distance.
    For futures cross margin with 1x (sederhana). Tambah leverage sesuai kebijakanmu.
    """
    risk_usdt = account_balance_usdt * (risk_pct / 100.0)
    stop_dist = abs(entry - stop)
    if stop_dist <= 0:
        return 0.0
    # Perkiraan qty = risk / stop_distance
    qty = risk_usdt / stop_dist
    return max(qty, 0.0)
