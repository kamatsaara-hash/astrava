import yfinance as yf
import pandas as pd
import numpy as np


def safe_float(value, default=0.0):
    try:
        if pd.isna(value):
            return default
        return float(value)
    except Exception:
        return default


def calculate_rsi(close_series, period=14):
    delta = close_series.diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()

    # Prevent division by zero
    avg_loss = avg_loss.replace(0, np.nan)

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))

    return rsi


def get_market_data(ticker: str) -> dict:

    stock = yf.Ticker(ticker)

    # Fetch 3 months for stable indicators
    hist = stock.history(period="3mo")

    if hist.empty:
        raise ValueError("No data found for ticker")

    # Drop missing values
    hist = hist.dropna()

    close = hist["Close"]
    volume = hist["Volume"]

    current_price = safe_float(close.iloc[-1])
    ema20 = safe_float(close.ewm(span=20).mean().iloc[-1])
    ema50 = safe_float(close.ewm(span=50).mean().iloc[-1])

    rsi_series = calculate_rsi(close)
    rsi_value = safe_float(rsi_series.iloc[-1], default=50.0)

    return {
        "current_price": current_price,
        "ema_20": ema20,
        "ema_50": ema50,
        "volume": int(volume.iloc[-1]) if not pd.isna(volume.iloc[-1]) else 0,
        "rsi": rsi_value,
        "price_history": close.tolist(),
        "volume_history": volume.tolist(),
    }