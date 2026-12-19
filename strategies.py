import pandas as pd
import numpy as np
from config import DIGITS

def _calc_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Menghitung Average True Range (ATR)."""
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift(1)).abs()
    low_close = (df["low"] - df["close"].shift(1)).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.rolling(window=period).mean()

def _format_signal(bot_name: str, direction: str, entry: float, sl: float, tp: float, reason: str, tf: str = "M15") -> str:
    """Format pesan sinyal rapi untuk Telegram."""
    emoji = "🟢" if direction == "BUY" else "🔴"
    return (
        f"{emoji} <b>SINYAL {direction} — {bot_name}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📊 Pair: <b>XAUUSD ({tf})</b>\n"
        f"💰 Entry: <b>{entry:.{DIGITS}f}</b>\n"
        f"🛑 SL: <b>{sl:.{DIGITS}f}</b>\n"
        f"🎯 TP: <b>{tp:.{DIGITS}f}</b>\n"
        f"📝 Alasan: {reason}"
    )

# 1. FIB STRUCTURE PRO
def check_fib_struct(df: pd.DataFrame, tf: str = "M15") -> str | None:
    if len(df) < 50:
        return None
    recent = df.iloc[-40:-2]
    swing_high = recent["high"].max()
    swing_low = recent["low"].min()
    rng = swing_high - swing_low
    if rng <= 0:
        return None

    last = df.iloc[-2]  # candle yang baru tutup
    prev = df.iloc[-3]
    fib_618_buy = swing_high - 0.618 * rng
    fib_618_sell = swing_low + 0.618 * rng

    # BUY: retracement ke area Fib 0.618 dan bullish close
    if last["low"] <= fib_618_buy and last["close"] > fib_618_buy and last["close"] > last["open"]:
        entry = last["close"]
        sl = swing_low - 0.50
        tp = entry + (entry - sl) * 2.0
        return _format_signal("FIB_STRUCT_PRO", "BUY", entry, sl, tp, "Pantulan Fib 0.618 + Bullish Close", tf)

    # SELL: retracement ke area Fib 0.618 dan bearish close
    if last["high"] >= fib_618_sell and last["close"] < fib_618_sell and last["close"] < last["open"]:
        entry = last["close"]
        sl = swing_high + 0.50
        tp = entry - (sl - entry) * 2.0
        return _format_signal("FIB_STRUCT_PRO", "SELL", entry, sl, tp, "Pantulan Fib 0.618 + Bearish Close", tf)
    return None

# 2. ZONA + WICK PRO
def check_zona_wick(df: pd.DataFrame, tf: str = "M15") -> str | None:
    if len(df) < 30:
        return None
    last = df.iloc[-2]
    body = abs(last["close"] - last["open"])
    upper_wick = last["high"] - max(last["open"], last["close"])
    lower_wick = min(last["open"], last["close"]) - last["low"]
    if body == 0:
        body = 0.01

    support = df.iloc[-25:-2]["low"].min()
    resistance = df.iloc[-25:-2]["high"].max()

    if lower_wick >= 2.0 * body and last["low"] <= support + 0.80:
        entry = last["close"]
        sl = last["low"] - 0.50
        tp = entry + (entry - sl) * 2.0
        return _format_signal("ZONA_WICK_PRO", "BUY", entry, sl, tp, "Wick Rejection di Zona Support", tf)

    if upper_wick >= 2.0 * body and last["high"] >= resistance - 0.80:
        entry = last["close"]
        sl = last["high"] + 0.50
        tp = entry - (sl - entry) * 2.0
        return _format_signal("ZONA_WICK_PRO", "SELL", entry, sl, tp, "Wick Rejection di Zona Resistance", tf)
    return None

# 3. SUPERTREND PRO
def check_supertrend(df: pd.DataFrame, tf: str = "M15", period: int = 10, multiplier: float = 3.0) -> str | None:
    if len(df) < 40:
        return None
    df = df.copy()
    atr = _calc_atr(df, period)
    hl2 = (df["high"] + df["low"]) / 2
    upper = hl2 + (multiplier * atr)
    lower = hl2 - (multiplier * atr)

    in_uptrend = [True] * len(df)
    for i in range(1, len(df)):
        if df["close"].iloc[i] > upper.iloc[i - 1]:
            in_uptrend[i] = True
        elif df["close"].iloc[i] < lower.iloc[i - 1]:
            in_uptrend[i] = False
        else:
            in_uptrend[i] = in_uptrend[i - 1]

    # Cek perubahan tren di candle yang baru tutup (-2) dibanding sebelumnya (-3)
    if in_uptrend[-2] and not in_uptrend[-3]:
        entry = df["close"].iloc[-2]
        sl = lower.iloc[-2]
        tp = entry + (entry - sl) * 1.8
        return _format_signal("SUPERTREND_PRO", "BUY", entry, sl, tp, "SuperTrend Flip ke Bullish", tf)

    if not in_uptrend[-2] and in_uptrend[-3]:
        entry = df["close"].iloc[-2]
        sl = upper.iloc[-2]
        tp = entry - (sl - entry) * 1.8
        return _format_signal("SUPERTREND_PRO", "SELL", entry, sl, tp, "SuperTrend Flip ke Bearish", tf)
    return None

# 4. SMC GOLD PRO (Break of Structure / Liquidity Sweep)
def check_smc_gold(df: pd.DataFrame, tf: str = "M15") -> str | None:
    if len(df) < 35:
        return None
    last = df.iloc[-2]
    prev_low = df.iloc[-20:-2]["low"].min()
    prev_high = df.iloc[-20:-2]["high"].max()

    # Sweep low lalu close di atas low sebelumnya (Bullish)
    if last["low"] < prev_low and last["close"] > prev_low and last["close"] > last["open"]:
        entry = last["close"]
        sl = last["low"] - 0.50
        tp = entry + (entry - sl) * 2.5
        return _format_signal("SMC_GOLD_PRO", "BUY", entry, sl, tp, "Liquidity Sweep Low + Reclaim", tf)

    # Sweep high lalu close di bawah high sebelumnya (Bearish)
    if last["high"] > prev_high and last["close"] < prev_high and last["close"] < last["open"]:
        entry = last["close"]
        sl = last["high"] + 0.50
        tp = entry - (sl - entry) * 2.5
        return _format_signal("SMC_GOLD_PRO", "SELL", entry, sl, tp, "Liquidity Sweep High + Rejection", tf)
    return None

# 5. SMC FVG PRO (Fair Value Gap)
def check_smc_fvg(df: pd.DataFrame, tf: str = "M15") -> str | None:
    if len(df) < 20:
        return None
    c1 = df.iloc[-4]
    c3 = df.iloc[-2]

    # Bullish FVG: Low candle 3 > High candle 1
    if c3["low"] > c1["high"] + 0.30:
        entry = c3["close"]
        sl = c1["high"] - 0.50
        tp = entry + (entry - sl) * 2.0
        return _format_signal("SMC_FVG_PRO", "BUY", entry, sl, tp, "Bullish Fair Value Gap Terbentuk", tf)

    # Bearish FVG: High candle 3 < Low candle 1
    if c3["high"] < c1["low"] - 0.30:
        entry = c3["close"]
        sl = c1["low"] + 0.50
        tp = entry - (sl - entry) * 2.0
        return _format_signal("SMC_FVG_PRO", "SELL", entry, sl, tp, "Bearish Fair Value Gap Terbentuk", tf)
    return None

# 6. OB + FVG PRO (Order Block + Fair Value Gap)
def check_ob_fvg(df: pd.DataFrame, tf: str = "M15") -> str | None:
    if len(df) < 20:
        return None
    c1 = df.iloc[-4]  # kandidat OB
    c2 = df.iloc[-3]  # candle impulsif
    c3 = df.iloc[-2]

    # Bullish OB + FVG
    if c1["close"] < c1["open"] and c2["close"] > c2["open"] and c3["low"] > c1["high"] + 0.25:
        entry = c3["close"]
        sl = c1["low"] - 0.50
        tp = entry + (entry - sl) * 2.0
        return _format_signal("OB_FVG_PRO", "BUY", entry, sl, tp, "Bullish Order Block + FVG", tf)

    # Bearish OB + FVG
    if c1["close"] > c1["open"] and c2["close"] < c2["open"] and c3["high"] < c1["low"] - 0.25:
        entry = c3["close"]
        sl = c1["high"] + 0.50
        tp = entry - (sl - entry) * 2.0
        return _format_signal("OB_FVG_PRO", "SELL", entry, sl, tp, "Bearish Order Block + FVG", tf)
    return None
