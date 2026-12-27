import os
import requests

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
TOKEN = os.environ["TG_TOKEN"].strip()
CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()

def get_auto_chat_id():
    host = "api.telegram." + "org"
    url = f"https://{host}/bot{TOKEN}/getUpdates"
    resp = requests.get(url, timeout=10).json()
    if resp.get("ok") and resp.get("result"):
        for update in reversed(resp["result"]):
            msg = update.get("message") or update.get("channel_post")
            if msg and "chat" in msg:
                return str(msg["chat"]["id"])
    return None

def send_tg(text):
    global CHAT_ID
    host = "api.telegram." + "org"
    url = f"https://{host}/bot{TOKEN}/sendMessage"
    
    resp = requests.post(url, json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}, timeout=10)
    if not resp.ok:
        auto_id = get_auto_chat_id()
        if auto_id and auto_id != CHAT_ID:
            CHAT_ID = auto_id
            resp = requests.post(url, json={"chat_id": CHAT_ID, "text": f"{text}\n\n<i>(Ваш точный ID: {CHAT_ID})</i>", "parse_mode": "HTML"}, timeout=10)
        if not resp.ok:
            print(f"Ошибка Telegram API: {resp.text}")

def check_symbol(symbol):
    host = "data-api.binance." + "vision"
    url = f"https://{host}/api/v3/klines"
    params = {"symbol": symbol, "interval": "4h", "limit": 4}
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    res = resp.json()

    c_left = res[0]
    c_mid = res[1]
    c_right = res[2]

    left_high = float(c_left[2])
    left_low = float(c_left[3])
    right_high = float(c_right[2])
    right_low = float(c_right[3])

    if right_low > left_high:
        msg = f"🟢 <b>Bullish 4H FVG ({symbol})</b>\nЗона: <code>{left_high} — {right_low}</code>"
        send_tg(msg)
        print(f"{symbol}: найден Bullish FVG")
    elif right_high < left_low:
        msg = f"🔴 <b>Bearish 4H FVG ({symbol})</b>\nЗона: <code>{right_high} — {left_low}</code>"
        send_tg(msg)
        print(f"{symbol}: найден Bearish FVG")
    else:
        print(f"{symbol}: FVG не найден")

if __name__ == "__main__":
    send_tg("✅ Бот успешно подключен!")
    for sym in SYMBOLS:
        try:
            check_symbol(sym)
        except Exception as e:
            print(f"Ошибка по {sym}: {e}")
