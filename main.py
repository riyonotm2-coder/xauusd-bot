import asyncio
import logging
from config import ENABLED_BOTS, ZONA_WICK_LTF
from data_feed import start_websocket_feed
from telegram_notifier import send_telegram_message
from strategies import (
    check_fib_struct,
    check_zona_wick,
    check_supertrend,
    check_smc_gold,
    check_smc_fvg,
    check_ob_fvg,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# Mencegah pengiriman sinyal ganda pada candle yang sama
LAST_SIGNAL_TIME = {}

async def on_new_candle(timeframe: str, df):
    """Dipanggil otomatis setiap kali ada candle baru terbentuk."""
    if df.empty or len(df) < 5:
        return

    candle_time = str(df.iloc[-2]["datetime"])
    tasks = []

    def queue_if_new(bot_name: str, signal_msg: str | None):
        if signal_msg:
            key = f"{bot_name}_{timeframe}"
            if LAST_SIGNAL_TIME.get(key) != candle_time:
                LAST_SIGNAL_TIME[key] = candle_time
                tasks.append(send_telegram_message(signal_msg))

    # 1. ZONA_WICK_PRO (sesuai setting ZONA_WICK_LTF di config.py)
    if timeframe == ZONA_WICK_LTF and ENABLED_BOTS.get("ZONA_WICK_PRO"):
        queue_if_new("ZONA_WICK_PRO", check_zona_wick(df, timeframe))

    # 2. Strategi M15 lainnya
    if timeframe == "M15":
        if ENABLED_BOTS.get("FIB_STRUCT_PRO"):
            queue_if_new("FIB_STRUCT_PRO", check_fib_struct(df, "M15"))
        if ENABLED_BOTS.get("SUPERTREND_PRO"):
            queue_if_new("SUPERTREND_PRO", check_supertrend(df, "M15"))
        if ENABLED_BOTS.get("SMC_GOLD_PRO"):
            queue_if_new("SMC_GOLD_PRO", check_smc_gold(df, "M15"))
        if ENABLED_BOTS.get("SMC_FVG_PRO"):
            queue_if_new("SMC_FVG_PRO", check_smc_fvg(df, "M15"))
        if ENABLED_BOTS.get("OB_FVG_PRO"):
            queue_if_new("OB_FVG_PRO", check_ob_fvg(df, "M15"))

    if tasks:
        await asyncio.gather(*tasks)

async def main():
    logger.info("Memulai XAUUSD 6-in-1 Radar Bot...")
    active_list = [k for k, v in ENABLED_BOTS.items() if v]
    await send_telegram_message(
        "🚀 <b>XAUUSD Radar Bot ONLINE!</b>\n"
        f"Bot aktif ({len(active_list)}): {', '.join(active_list)}"
    )
    await start_websocket_feed(on_new_candle)

if __name__ == "__main__":
    asyncio.run(main())
