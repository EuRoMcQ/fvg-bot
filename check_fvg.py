import json
import os
import time
import requests
from datetime import datetime, timezone

TG_TOKEN = (os.getenv("TG_TOKEN") or "").strip()
TG_CHAT_ID = (os.getenv("TG_CHAT_ID") or "").strip()

# Список фьючерсных пар на OKX
SYMBOLS = [
    "BTC-USDT-SWAP",
    "ETH-USDT-SWAP",
]

# Оставляем 4-часовой таймфрейм
TIMEFRAME = "4H"

# Файл для запоминания уже отправленных сигналов (защита от дублей при запуске каждые 2 часа)
STATE_FILE = "sent_fvg.json"


def load_sent_signals() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_sent_signals(state: dict):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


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
        "disable_web_page_preview": True,
    }
    response = requests.post(url, json=payload, timeout=10)
    if not response.ok:
        print(f"Ответ Telegram ({response.status_code}): {response.text}")
        response.raise_for_status()


def get_closed_candles(symbol: str, bar: str = TIMEFRAME, limit: int = 5):
    okx_host = "www" + "." + "okx" + "." + "com"
    url = f"https://{okx_host}/api/v5/market/candles"
    params = {"instId": symbol, "bar": bar, "limit": limit}
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    if data.get("code") != "0":
        raise RuntimeError(f"Ошибка OKX API: {data.get('msg')}")

    # Фильтруем только закрытые 4H свечи (confirm == "1")
    raw_list = data["data"]
    closed = [k for k in raw_list if k[8] == "1"]
    closed.reverse()

    candles = []
    for k in closed:
        candles.append({
            "open_time": int(k[0]),
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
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
            "time": c0["open_time"],
        }

    # Bearish FVG
    if c0["high"] < c2["low"] and c1["close"] < c1["open"]:
        return {
            "type": "🔴 SHORT FVG (4H)",
            "top": c2["low"],
            "bottom": c0["high"],
            "time": c0["open_time"],
        }

    return None


def main():
    sent_state = load_sent_signals()
    found_signals = []
    state_updated = False

    for symbol in SYMBOLS:
        try:
            candles = get_closed_candles(symbol, TIMEFRAME)
            fvg = check_fvg(candles)
            clean_name = symbol.replace("-USDT-SWAP", "USDT")

            if fvg:
                candle_time = fvg["time"]
                # Проверяем, не отправляли ли мы уже этот 4H FVG 2 часа назад
                if sent_state.get(symbol) == candle_time:
                    print(f"{clean_name}: 4H FVG уже был отправлен ранее, пропускаем.")
                    continue

                dt_str = datetime.fromtimestamp(
                    candle_time / 1000, tz=timezone.utc
                ).strftime("%Y-%m-%d %H:%M UTC")
                found_signals.append(
                    f"<b>{clean_name}</b> — {fvg['type']}\n"
                    f"Зона: <code>{fvg['bottom']}</code> — <code>{fvg['top']}</code>\n"
                    f"Свеча: {dt_str}"
                )
                sent_state[symbol] = candle_time
                state_updated = True

            time.sleep(0.1)
        except Exception as e:
            print(f"Ошибка при проверке {symbol}: {e}")

    if found_signals:
        header = "📊 <b>Найдены новые 4H FVG:</b>\n\n"
        send_telegram(header + "\n\n".join(found_signals))
        print("Новые сигналы успешно отправлены в Telegram.")
        if state_updated:
            save_sent_signals(sent_state)
    else:
        print("Новых 4H FVG нет (либо они уже были отправлены).")


if __name__ == "__main__":
    main()
        print("Новых 4H FVG нет, отправлено тестовое уведомление.")

if __name__ == "__main__":
    main()
