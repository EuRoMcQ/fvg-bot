def send_telegram(message: str):
    if not TG_TOKEN or not TG_CHAT_ID:
        print("Ошибка: не заданы секреты TG_TOKEN или TG_CHAT_ID")
        return
    url = "https://" + "api.telegram.org/bot" + TG_TOKEN + "/sendMessage"
    payload = {
        "chat_id": TG_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    response = requests.post(url, json=payload, timeout=10)
    response.raise_for_status()

def get_closed_candles(symbol: str, interval: str = "240", limit: int = 5):
    url = "https://" + "https://bybit.com"
    params = {
        "category": "linear",
        "symbol": symbol,
        "interval": interval,
        "limit": limit
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    if data.get("retCode") != 0:
        raise RuntimeError(f"Ошибка Bybit API: {data.get('retMsg')}")

    raw_list = data["result"]["list"]
    closed = list(reversed(raw_list[1:]))

    candles = []
    for k in closed:
        candles.append({
            "open_time": int(k[0]),
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4])
        })
    return candles
