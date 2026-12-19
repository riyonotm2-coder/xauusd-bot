import asyncio
import json
import logging
from datetime import datetime, timezone
import httpx
import pandas as pd
import websockets
from config import TWELVE_DATA_API_KEY, SYMBOL

logger = logging.getLogger(__name__)

# Menyimpan riwayat candle untuk setiap timeframe
CANDLE_DATA = {
    "M5": pd.DataFrame(),
    "M15": pd.DataFrame(),
    "H1": pd.DataFrame(),
}

async def fetch_initial_history(timeframe: str, interval_str: str, outputsize: int = 120):
    """Mengambil data historis awal via REST API saat bot baru dinyalakan."""
    if not TWELVE_DATA_API_KEY:
        logger.warning("TWELVE_DATA_API_KEY belum diatur.")
        return

    url = (
        f"https://api.twelvedata.com/time_series"
        f"?symbol={SYMBOL}&interval={interval_str}&outputsize={outputsize}"
        f"&apikey={TWELVE_DATA_API_KEY}"
    )
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url)
            data = resp.json()
            if "values" not in data:
                logger.error(f"Gagal ambil history {timeframe}: {data}")
                return

            df = pd.DataFrame(data["values"])
            df["datetime"] = pd.to_datetime(df["datetime"])
            for col in ["open", "high", "low", "close"]:
                df[col] = df[col].astype(float)
            df = df.sort_values("datetime").reset_index(drop=True)
            CANDLE_DATA[timeframe] = df
            logger.info(f"Berhasil muat {len(df)} candle awal untuk {timeframe}.")
    except Exception as e:
        logger.error(f"Error fetch_initial_history {timeframe}: {e}")


def update_candle_with_price(timeframe: str, tf_minutes: int, price: float, timestamp: float):
    """Memperbarui candle berjalan atau membuat candle baru saat menit berganti."""
    df = CANDLE_DATA[timeframe]
    if df.empty:
        return False

    dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
    # Bulatkan waktu ke awal candle sesuai timeframe
    bucket_minute = (dt.minute // tf_minutes) * tf_minutes
    candle_time = dt.replace(minute=bucket_minute, second=0, microsecond=0, tzinfo=None)

    last_time = df.iloc[-1]["datetime"]
    is_new_candle = False

    if candle_time > last_time:
        new_row = pd.DataFrame([{
            "datetime": candle_time,
            "open": price,
            "high": price,
            "low": price,
            "close": price,
        }])
        CANDLE_DATA[timeframe] = pd.concat([df, new_row], ignore_index=True).iloc[-200:]
        is_new_candle = True
    else:
        idx = df.index[-1]
        CANDLE_DATA[timeframe].at[idx, "close"] = price
        if price > df.at[idx, "high"]:
            CANDLE_DATA[timeframe].at[idx, "high"] = price
        if price < df.at[idx, "low"]:
            CANDLE_DATA[timeframe].at[idx, "low"] = price

    return is_new_candle


async def start_websocket_feed(on_new_candle_callback):
    """Menjalankan koneksi WebSocket real-time ke Twelve Data."""
    await fetch_initial_history("M5", "5min")
    await fetch_initial_history("M15", "15min")
    await fetch_initial_history("H1", "1h")

    if not TWELVE_DATA_API_KEY:
        logger.error("WebSocket tidak bisa dimulai: TWELVE_DATA_API_KEY kosong.")
        return

    ws_url = f"wss://ws.twelvedata.com/v1/quotes/price?apikey={TWELVE_DATA_API_KEY}"

    while True:
        try:
            logger.info("Menghubungkan ke WebSocket Twelve Data...")
            async with websockets.connect(ws_url, ping_interval=20, ping_timeout=20) as ws:
                sub_msg = {
                    "action": "subscribe",
                    "params": {"symbols": SYMBOL},
                }
                await ws.send(json.dumps(sub_msg))
                logger.info(f"Terhubung! Berlangganan harga real-time {SYMBOL}.")

                async for message in ws:
                    data = json.loads(message)
                    if data.get("event") == "price":
                        price = float(data["price"])
                        ts = float(data.get("timestamp", datetime.now(timezone.utc).timestamp()))

                        new_m5 = update_candle_with_price("M5", 5, price, ts)
                        new_m15 = update_candle_with_price("M15", 15, price, ts)
                        new_h1 = update_candle_with_price("H1", 60, price, ts)

                        if new_m5:
                            await on_new_candle_callback("M5", CANDLE_DATA["M5"])
                        if new_m15:
                            await on_new_candle_callback("M15", CANDLE_DATA["M15"])
                        if new_h1:
                            await on_new_candle_callback("H1", CANDLE_DATA["H1"])

        except Exception as e:
            logger.error(f"Koneksi WebSocket terputus: {e}. Mencoba ulang dalam 5 detik...")
            await asyncio.sleep(5)
