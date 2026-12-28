import os
import time
from datetime import datetime, timezone, timedelta
import requests

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TOKEN = os.environ["TG_TOKEN"].strip()
# Подставлен ваш ID со скриншота, если в переменных окружения он не задан
CHAT_ID = os.environ.get("TG_CHAT_ID", "399428477").strip()
MIN_GAP_PCT = 0.05  # Минимальный размер FVG в % (0.05% убирает совсем мелкий шум)

# Запоминаем время последней проверенной свечи, чтобы не слать дубли
last_checked_candle = {}


def send_tg(text):
    host = "api.telegram." + "org"
    url = f"https://{host}/bot{TOKEN}/sendMessage"
    try:
        resp = requests.post(
            url,
            json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"},
            timeout=10,
        )
        if not resp.ok:
            print(f"[{now_str()}] Ошибка Telegram API: {resp.text}")
    except Exception as e:
        print(f"[{now_str()}] Ошибка сети Telegram: {e}")


def now_str():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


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

    # Время открытия 3-й свечи (уникальный ID паттерна)
    candle_id = c_right[0]
    if last_checked_candle.get(symbol) == candle_id:
        return
    last_checked_candle[symbol] = candle_id

    left_high = float(c_left[2])
    left_low = float(c_left[3])
    right_high = float(c_right[2])
    right_low = float(c_right[3])
    close_price = float(c_right[4])

    if right_low > left_high:
        gap_pct = (right_low - left_high) / left_high * 100
        if gap_pct >= MIN_GAP_PCT:
            msg = (
                f"🟢 <b>Bullish 4H FVG ({symbol})</b>\n"
                f"Зона: <code>{left_high} — {right_low}</code> ({gap_pct:.2f}%)\n"
                f"Цена закрытия: <code>{close_price}</code>"
            )
            send_tg(msg)
            print(f"[{now_str()}] {symbol}: найден Bullish FVG ({gap_pct:.2f}%)")
    elif right_high < left_low:
        gap_pct = (left_low - right_high) / left_low * 100
        if gap_pct >= MIN_GAP_PCT:
            msg = (
                f"🔴 <b>Bearish 4H FVG ({symbol})</b>\n"
                f"Зона: <code>{right_high} — {left_low}</code> ({gap_pct:.2f}%)\n"
                f"Цена закрытия: <code>{close_price}</code>"
            )
            send_tg(msg)
            print(f"[{now_str()}] {symbol}: найден Bearish FVG ({gap_pct:.2f}%)")
    else:
        print(f"[{now_str()}] {symbol}: FVG не найден")


def seconds_until_next_4h():
    now = datetime.now(timezone.utc)
    next_hour = ((now.hour // 4) + 1) * 4
    next_run = now.replace(hour=0, minute=0, second=5, microsecond=0) + timedelta(hours=next_hour)
    return max(1, (next_run - now).total_seconds())


if __name__ == "__main__":
    print(f"[{now_str()}] Бот запущен. Выполняю первичную проверку...")
    for sym in SYMBOLS:
        try:
            check_symbol(sym)
        except Exception as e:
            print(f"[{now_str()}] Ошибка по {sym}: {e}")

    while True:
        wait_sec = seconds_until_next_4h()
        print(f"[{now_str()}] Сплю {int(wait_sec // 60)} мин {int(wait_sec % 60)} сек до закрытия следующей 4H свечи...")
        time.sleep(wait_sec)

        for sym in SYMBOLS:
            try:
                check_symbol(sym)
            except Exception as e:
                print(f"[{now_str()}] Ошибка по {sym}: {e}")
