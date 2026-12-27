import os
import requests

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
TOKEN = os.environ["TG_TOKEN"]
CHAT_ID = os.environ["TG_CHAT_ID"]

def send_tg(text):
    url = f"https://telegram.org{TOKEN}/sendMessage"
    resp = requests.post(url, json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}, timeout=10)
    if not resp.ok:
        print(f"Ошибка Telegram API: {resp.text}")

def check_symbol(symbol):
    url = "https://binance.vision"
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
        msg = (
            f"🟢 <b>Bullish 4H FVG ({symbol})</b>\n"
            f"Зона: <code>{left_high} — {right_low}</code>"
        )
        send_tg(msg)
        print(f"{symbol}: найден Bullish FVG ({left_high} - {right_low})")
    elif right_high < left_low:
        msg = (
            f"🔴 <b>Bearish 4H FVG ({symbol})</b>\n"
            f"Зона: <code>{right_high} — {left_low}</code>"
        )
        send_tg(msg)
        print(f"{symbol}: найден Bearish FVG ({right_high} - {left_low})")
    else:
        print(f"{symbol}: FVG не найден")

if __name__ == "__main__":
    for sym in SYMBOLS:
        try:
            check_symbol(sym)
        except Exception as e:
            print(f"Ошибка по {sym}: {e}")
