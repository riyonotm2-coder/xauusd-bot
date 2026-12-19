import asyncio
import logging
import httpx
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

logger = logging.getLogger(__name__)

async def send_telegram_message(text: str) -> bool:
    """Mengirim pesan ke Telegram secara asinkron (non-blocking)."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("Token atau Chat ID Telegram belum diatur di Environment Variables.")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, json=payload)
            if response.status_code == 200:
                logger.info("Sinyal berhasil terkirim ke Telegram.")
                return True
            else:
                logger.error(f"Gagal kirim Telegram: {response.status_code} - {response.text}")
                return False
    except Exception as e:
        logger.error(f"Error koneksi Telegram: {e}")
        return False
