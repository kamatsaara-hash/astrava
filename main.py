from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import random
from datetime import datetime

app = FastAPI(title="Stock AI API")

# -----------------------------
# CORS (Allow frontend access)
# -----------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change to your frontend URL in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------
# Utility Functions
# -----------------------------
def generate_stock_prediction(symbol: str):
    """
    Generate dynamic but consistent prediction per symbol
    """
    seed = sum(ord(c) for c in symbol)
    random.seed(seed)

    direction = random.choice(["Bullish", "Bearish"])
    confidence = round(random.uniform(0.60, 0.92), 2)

    return direction, confidence


def generate_news(symbol: str):
    headlines = [
        f"{symbol} reports strong quarterly earnings",
        f"Analysts upgrade {symbol} outlook",
        f"{symbol} expands into new markets",
        f"{symbol} faces regulatory scrutiny",
        f"Institutional investors increase stake in {symbol}",
    ]

    random.shuffle(headlines)

    return headlines[:3]


def generate_social_sentiment(symbol: str):
    sentiments = ["Very Positive", "Positive", "Neutral", "Negative"]
    return random.choice(sentiments)


# -----------------------------
# Routes
# -----------------------------
@app.get("/")
def root():
    return {
        "message": "Stock AI API is running",
        "timestamp": datetime.utcnow()
    }


@app.get("/predict/{symbol}")
def predict(symbol: str):
    symbol = symbol.upper()
    direction, confidence = generate_stock_prediction(symbol)

    return {
        "symbol": symbol,
        "prediction": direction,
        "confidence_percent": confidence * 100,
        "last_updated": datetime.utcnow()
    }


@app.get("/news/{symbol}")
def news(symbol: str):
    symbol = symbol.upper()

    return {
        "symbol": symbol,
        "news": generate_news(symbol),
        "last_updated": datetime.utcnow()
    }


@app.get("/social/{symbol}")
def social(symbol: str):
    symbol = symbol.upper()

    return {
        "symbol": symbol,
        "social_sentiment": generate_social_sentiment(symbol),
        "last_updated": datetime.utcnow()
    }