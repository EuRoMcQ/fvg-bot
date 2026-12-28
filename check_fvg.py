import os
import requests
from datetime import datetime, timezone

TG_TOKEN = os.getenv("TG_TOKEN")
TG_CHAT_ID = os.getenv("TG_CHAT_ID")

# Список монет (фьючерсы Bybit USDT)
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
TIMEFRAME = "240"  # 240 минут = 4 часа

def send_telegram(message: str):
    if not TG_TOKEN or not TG_CHAT_ID:
        print("Ошибка: не заданы секреты TG_TOKEN или TG_CHAT_ID")
        return
    tg_host = "api" + "." + "telegram" + "." + "org"
    url = f"https://{tg_host}/bot{TG_TOKEN}/sendMessage"
    payload = {
        "chat_id": TG_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    response = requests.post(url, json=payload, timeout=10)
    response.raise_for_status()

def get_closed_candles(symbol: str, interval: str = "240", limit: int = 5):
    bybit_host = "api" + "." + "bybit" + "." + "com"
    url = f"https://{bybit_host}/v5/market/kline"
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

    # Bybit отдаёт свечи от новых к старым; [0] — текущая незакрытая свеча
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

def check_fvg(candles: list):
    if len(candles) < 3:
        return None

    c2 = candles[-3]
    c1 = candles[-2]
    c0 = candles[-1]

    # Bullish FVG
    if c0["low"] > c2["high"] and c1["close"] > c1["open"]:
        return {
            "type": "🟢 LONG FVG (4H)",
            "top": c0["low"],
            "bottom": c2["high"],
            "time": c0["open_time"]
        }

    # Bearish FVG
    if c0["high"] < c2["low"] and c1["close"] < c1["open"]:
        return {
            "type": "🔴 SHORT FVG (4H)",
            "top": c2["low"],
            "bottom": c0["high"],
            "time": c0["open_time"]
        }

    return None

def main():
    found_signals = []

    for symbol in SYMBOLS:
        try:
            candles = get_closed_candles(symbol, TIMEFRAME)
            fvg = check_fvg(candles)
            if fvg:
                dt_str = datetime.fromtimestamp(fvg["time"] / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                found_signals.append(
                    f"<b>{symbol}</b> — {fvg['type']}\n"
                    f"Зона: <code>{fvg['bottom']}</code> — <code>{fvg['top']}</code>\n"
                    f"Свеча: {dt_str}"
                )
        except Exception as e:
            print(f"Ошибка при проверке {symbol}: {e}")

    if found_signals:
        header = "📊 <b>Найдены новые 4H FVG:</b>\n\n"
        send_telegram(header + "\n\n".join(found_signals))
        print("Сигналы успешно отправлены в Telegram.")
    else:
        # Тестовое сообщение, чтобы убедиться, что бот работает
        send_telegram("✅ Сканер 4H FVG запущен: на последней закрытой свече новых имбалансов нет.")
        print("Новых 4H FVG нет, отправлено тестовое уведомление.")

if __name__ == "__main__":
    main()
