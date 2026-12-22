import json
import os
import urllib.request

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
EVENT_NAME = os.environ.get("GITHUB_EVENT_NAME", "")

SYMBOL = "BTCUSDT"
INTERVAL = "15m"
RSI_PERIOD = 14


def send_telegram(message: str) -> None:
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = json.dumps({"chat_id": TELEGRAM_CHAT_ID, "text": message}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        resp.read()


def get_closed_candle_rsi() -> tuple[float, float]:
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={SYMBOL}&interval={INTERVAL}&limit=200"
    with urllib.request.urlopen(url, timeout=15) as resp:
        klines = json.loads(resp.read().decode("utf-8"))

    # ตัดแท่งสุดท้ายที่ยังไม่ปิดออก ใช้เฉพาะแท่ง 15 นาทีที่ปิดสมบูรณ์แล้ว
    closed_closes = [float(k[4]) for k in klines[:-1]]
    deltas = [closed_closes[i] - closed_closes[i - 1] for i in range(1, len(closed_closes))]
    gains = [max(d, 0.0) for d in deltas]
    losses = [max(-d, 0.0) for d in deltas]

    # คำนวณ RSI แบบ Wilder's Smoothing ให้ตรงกับ TradingView
    avg_gain = sum(gains[:RSI_PERIOD]) / RSI_PERIOD
    avg_loss = sum(losses[:RSI_PERIOD]) / RSI_PERIOD
    for i in range(RSI_PERIOD, len(gains)):
        avg_gain = (avg_gain * (RSI_PERIOD - 1) + gains[i]) / RSI_PERIOD
        avg_loss = (avg_loss * (RSI_PERIOD - 1) + losses[i]) / RSI_PERIOD

    if avg_loss == 0:
        rsi = 100.0
    else:
        rs = avg_gain / avg_loss
        rsi = 100.0 - (100.0 / (1.0 + rs))

    return closed_closes[-1], rsi


def main() -> None:
    close_price, rsi_value = get_closed_candle_rsi()
    print(f"BTC/USDT (15m) ปิดแท่งล่าสุด | ราคา: {close_price:,.2f} | RSI: {rsi_value:.2f}")

    if rsi_value < 30:
        msg = (
            f"🟢 สัญญาณ BTC/USDT (15m)\n"
            f"RSI ปิดแท่งต่ำกว่า 30 (Oversold)\n"
            f"ค่า RSI: {rsi_value:.2f}\n"
            f"ราคาปิด: {close_price:,.2f} USDT"
        )
        send_telegram(msg)
    elif rsi_value > 70:
        msg = (
            f"🔴 สัญญาณ BTC/USDT (15m)\n"
            f"RSI ปิดแท่งสูงกว่า 70 (Overbought)\n"
            f"ค่า RSI: {rsi_value:.2f}\n"
            f"ราคาปิด: {close_price:,.2f} USDT"
        )
        send_telegram(msg)
    elif EVENT_NAME == "workflow_dispatch":
        msg = (
            f"✅ ทดสอบระบบสำเร็จ!\n"
            f"BTC/USDT (15m) ปิดแท่งล่าสุด\n"
            f"ค่า RSI: {rsi_value:.2f} (ยังไม่เข้าเงื่อนไข <30 หรือ >70)\n"
            f"ราคาปิด: {close_price:,.2f} USDT"
        )
        send_telegram(msg)


if __name__ == "__main__":
    main()
