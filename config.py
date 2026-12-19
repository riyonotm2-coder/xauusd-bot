import os

# === KREDENSIAL TELEGRAM (diisi nanti di pengaturan Render) ===
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "2134286408")

# === SUMBER DATA WEBSOCKET (Twelve Data Free Tier) ===
TWELVE_DATA_API_KEY = os.getenv("TWELVE_DATA_API_KEY", "")
SYMBOL = "XAU/USD"
DIGITS = 2  # Jumlah desimal harga XAUUSD

# === SAKLAR MANDIRI TIAP BOT (True = Aktif, False = Nonaktif) ===
ENABLED_BOTS = {
    "FIB_STRUCT_PRO": True,
    "ZONA_WICK_PRO": True,
    "SUPERTREND_PRO": True,
    "SMC_GOLD_PRO": True,
    "SMC_FVG_PRO": True,
    "OB_FVG_PRO": True,
}

# === SETTING TIMEFRAME AKTIF TIAP BOT ===
# Mendukung: "M5", "M15", "H1"
ZONA_WICK_LTF = "M15"  # Bisa diubah ke "M5"
