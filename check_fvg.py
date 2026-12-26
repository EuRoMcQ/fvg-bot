import os
import requests

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
TOKEN = os.environ["TG_TOKEN"]
CHAT_ID = os.environ["TG_CHAT_ID"]

def send_tg(text):
    url = "https://telegram.org" + TOKEN + "/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}, timeout=10)

def check_symbol(symbol):
    url = "https://binance.com"
    params = {"symbol": symbol, "interval": "4h", "limit": 4}
    res = requests.get(url, params=params, timeout=10).json()
    
    c_left  = res[0]
    c_mid   = res[1]
    c_right = res[2]
    
    l_high, l_low = float(c_left[2]), float(c_left[3])
    m_open, m_close = float(c_mid[1]), float(c_mid[4])
    r_high, r_low = float(c_right[2]), float(c_right[3])
    
    if r_low > l_high and m_close > m_open:
        msg = (
            f"🟢 <b>{symbol}: Появился новый 4H Long FVG!</b>\n"
            f"Зона: <code>{l_high} — {r_low}</code>"
        )
        send_tg(msg)
        
    elif r_high < l_low and m_close < m_open:
        msg = (
            f"🔴 <b>{symbol}: Появился новый 4H Short FVG!</b>\n"
            f"Зона: <code>{r_high} — {l_low}</code>"
        )
        send_tg(msg)

if __name__ == "__main__":
    for sym in SYMBOLS:
        try:
            check_symbol(sym)
        except Exception as e:
            print(f"Ошибка по {sym}: {e}")
