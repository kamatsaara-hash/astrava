import os
import random
import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

# =====================================================
# LOAD ENV VARIABLES
# =====================================================
load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")

if not MONGO_URI:
    raise Exception("MONGO_URI not found in .env file")

# =====================================================
# DATABASE CONNECTION
# =====================================================
try:
    client = MongoClient(MONGO_URI)
    client.admin.command("ping")
    print("✅ Connected to MongoDB Atlas")
except ConnectionFailure:
    raise Exception("❌ Failed to connect to MongoDB Atlas")

db = client["ai_stock_dashboard"]
users_collection = db["users"]

# =====================================================
# FASTAPI APP
# =====================================================
app = FastAPI(title="AI Stock Market Sentiment Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Hackathon mode
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================
# GLOBAL MEMORY STORAGE
# =====================================================
LATEST_PREDICTIONS = {}

# =====================================================
# ROOT
# =====================================================
@app.get("/")
def home():
    return {"message": "AI Stock Dashboard Backend Running 🚀"}

# =====================================================
# SCHEMAS
# =====================================================
class UserCreate(BaseModel):
    email: EmailStr
    phone: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class ChatRequest(BaseModel):
    message: str

# =====================================================
# AUTH ROUTES
# =====================================================
@app.post("/signup")
def signup(user: UserCreate):
    if users_collection.find_one({"email": user.email}):
        raise HTTPException(status_code=400, detail="Email already exists")

    users_collection.insert_one(user.dict())
    return {"message": "User registered successfully"}

@app.post("/login")
def login(user: UserLogin):
    db_user = users_collection.find_one({"email": user.email})

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    if db_user["password"] != user.password:
        raise HTTPException(status_code=401, detail="Incorrect password")

    return {
        "message": "Login successful",
        "user": {
            "email": db_user["email"],
            "phone": db_user["phone"]
        }
    }

# =====================================================
# MARKET DATA (SIMULATED)
# =====================================================
@app.get("/market/{symbol}")
def get_market(symbol: str):
    now = datetime.datetime.now()
    data = []

    for i in range(30):
        data.append({
            "time": (now - datetime.timedelta(minutes=i)).isoformat(),
            "price": round(random.uniform(100, 500), 2),
            "volume": random.randint(1000, 10000),
            "moving_average": round(random.uniform(100, 500), 2),
        })

    return {"symbol": symbol.upper(), "data": data}

# =====================================================
# NEWS SENTIMENT
# =====================================================
@app.get("/news/{symbol}")
def get_news(symbol: str):
    return [
        {
            "headline": f"{symbol.upper()} reports strong quarterly earnings",
            "source": "Bloomberg",
            "timestamp": "2 hours ago",
            "sentiment": "positive"
        },
        {
            "headline": f"{symbol.upper()} faces regulatory scrutiny",
            "source": "Reuters",
            "timestamp": "5 hours ago",
            "sentiment": "negative"
        }
    ]

# =====================================================
# SOCIAL SENTIMENT
# =====================================================
@app.get("/social/{symbol}")
def get_social(symbol: str):
    return {
        "summary": {
            "positive": 63,
            "neutral": 16,
            "negative": 21
        }
    }

# =====================================================
# AI PREDICTION ENGINE (SIMULATED)
# =====================================================
@app.get("/predict/{symbol}")
def get_prediction(symbol: str):

    prediction = {
        "direction": "Bullish",
        "predicted_price": round(random.uniform(100, 500), 2),
        "confidence": random.randint(70, 90),
        "key_factors": [
            "+ Positive news sentiment",
            "+ Strong trading volume",
            "- Moderate volatility"
        ]
    }

    LATEST_PREDICTIONS[symbol.upper()] = prediction
    return prediction

# =====================================================
# PDF REPORT GENERATOR
# =====================================================
def generate_pdf_report(symbol: str):

    symbol = symbol.upper()

    if symbol not in LATEST_PREDICTIONS:
        raise HTTPException(status_code=404, detail="Run prediction first")

    prediction = LATEST_PREDICTIONS[symbol]
    news = get_news(symbol)
    social = get_social(symbol)

    # Simulated Backtesting
    backtest_accuracy = random.randint(75, 92)
    simulated_return = round(random.uniform(10, 30), 2)

    # Portfolio Recommendation
    if prediction["confidence"] >= 80:
        recommendation = "BUY"
    elif prediction["confidence"] >= 65:
        recommendation = "HOLD"
    else:
        recommendation = "SELL"

    file_name = f"{symbol}_Final_Report.pdf"
    doc = SimpleDocTemplate(file_name)
    elements = []
    styles = getSampleStyleSheet()

    # Title
    elements.append(Paragraph("AI Stock Market Intelligence Report", styles["Title"]))
    elements.append(Spacer(1, 20))

    # Stock Info
    elements.append(Paragraph(f"Stock Name: {symbol}", styles["Heading2"]))
    elements.append(Paragraph(
        f"Report Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 20))

    # Prediction Section
    elements.append(Paragraph("Prediction Summary", styles["Heading2"]))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(f"Direction: {prediction['direction']}", styles["Normal"]))
    elements.append(Paragraph(f"Predicted Price: ${prediction['predicted_price']}", styles["Normal"]))
    elements.append(Paragraph(f"Confidence: {prediction['confidence']}%", styles["Normal"]))
    elements.append(Spacer(1, 20))

    # Financial Sentiment
    elements.append(Paragraph("Financial News Sentiment", styles["Heading2"]))
    elements.append(Spacer(1, 10))
    for item in news:
        elements.append(Paragraph(
            f"- {item['headline']} ({item['sentiment']})",
            styles["Normal"]
        ))
        elements.append(Spacer(1, 5))
    elements.append(Spacer(1, 20))

    # Social Sentiment
    elements.append(Paragraph("Social Sentiment Summary", styles["Heading2"]))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(
        f"Positive: {social['summary']['positive']}%",
        styles["Normal"]
    ))
    elements.append(Paragraph(
        f"Neutral: {social['summary']['neutral']}%",
        styles["Normal"]
    ))
    elements.append(Paragraph(
        f"Negative: {social['summary']['negative']}%",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 20))

    # Backtesting
    elements.append(Paragraph("Backtesting Results", styles["Heading2"]))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(
        f"Historical Model Accuracy: {backtest_accuracy}%",
        styles["Normal"]
    ))
    elements.append(Paragraph(
        f"Simulated Historical Return: {simulated_return}%",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 20))

    # Portfolio Recommendation
    elements.append(Paragraph("Portfolio Recommendation", styles["Heading2"]))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(
        f"Final Recommendation: {recommendation}",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 20))

    elements.append(Paragraph(
        "Disclaimer: This AI-generated report is for research and educational purposes only. "
        "It does not constitute financial advice.",
        styles["Italic"]
    ))

    doc.build(elements)
    return file_name

# =====================================================
# DOWNLOAD REPORT
# =====================================================
@app.get("/download-report/{symbol}")
def download_report(symbol: str):
    file_path = generate_pdf_report(symbol)
    return FileResponse(
        path=file_path,
        filename=file_path,
        media_type="application/pdf"
    )

# =====================================================
# CHATBOT
# =====================================================
@app.post("/chat")
def chat(request: ChatRequest):
    msg = request.message.lower()

    if "why" in msg:
        reply = "The stock is predicted bullish due to strong sentiment and rising volume."
    elif "news" in msg:
        reply = "Latest financial news sentiment is mostly positive."
    elif "sentiment" in msg:
        reply = "Overall sentiment across financial and social media sources is positive."
    else:
        reply = "AI Assistant: Market conditions appear stable with moderate confidence."

    return {"reply": reply}