from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from datetime import datetime, timezone, timedelta
import json
import os
import io

from data_fetcher import get_market_data
from market_agent import analyze_market
from financial_news_agent import fetch_financial_news
from social_sentiment_agent import analyze_social_sentiment
from decision_agent import final_decision


app = FastAPI(title="Stock AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Simple file-based user store ──────────────────────────────────────────────
USERS_FILE = "users.json"

def load_users() -> dict:
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def save_users(users: dict):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)


# ── Auth schemas ──────────────────────────────────────────────────────────────
class SignUpRequest(BaseModel):
    email: str
    phone: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str


# ── Health ────────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"message": "Stock AI API is running", "timestamp": datetime.utcnow()}


# ── Auth ──────────────────────────────────────────────────────────────────────
@app.post("/signup")
def signup(body: SignUpRequest):
    users = load_users()
    if body.email in users:
        raise HTTPException(status_code=400, detail="Email already registered")
    users[body.email] = {"email": body.email, "phone": body.phone, "password": body.password}
    save_users(users)
    return {"message": "Account created successfully", "user": {"email": body.email, "phone": body.phone}}

@app.post("/login")
def login(body: LoginRequest):
    users = load_users()
    user = users.get(body.email)
    if not user or user["password"] != body.password:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"message": "Login successful", "user": {"email": user["email"], "phone": user.get("phone", "")}}


# ── Market data ───────────────────────────────────────────────────────────────
@app.get("/market/{symbol}")
def market(symbol: str):
    symbol = symbol.upper()
    try:
        data = get_market_data(symbol)
        return {"symbol": symbol, **data, "last_updated": datetime.utcnow()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Predict ───────────────────────────────────────────────────────────────────
@app.get("/predict/{symbol}")
def predict(symbol: str):
    symbol = symbol.upper()
    try:
        market_data = get_market_data(symbol)
        analysis = analyze_market(market_data)

        direction = analysis.get("price_direction", "Neutral")
        confidence = analysis.get("confidence_score", 50)
        current_price = market_data.get("current_price", 0)

        delta = 0.015 if direction == "Up" else (-0.015 if direction == "Down" else 0)
        predicted_price = round(current_price * (1 + delta), 2)

        return {
            "symbol": symbol,
            "direction": direction,
            "predicted_price": predicted_price,
            "confidence": round(float(confidence), 1),
            "technical_summary": analysis.get("technical_summary", ""),
            "key_signals": analysis.get("key_signals", []),
            "last_updated": datetime.utcnow(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── News ──────────────────────────────────────────────────────────────────────
@app.get("/news/{symbol}")
def news(symbol: str):
    symbol = symbol.upper()
    try:
        articles = fetch_financial_news(symbol)
        return {"symbol": symbol, "articles": articles, "last_updated": datetime.utcnow()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Social ────────────────────────────────────────────────────────────────────
@app.get("/social/{symbol}")
def social(symbol: str):
    symbol = symbol.upper()
    try:
        result = analyze_social_sentiment(symbol)
        return {"symbol": symbol, **result, "last_updated": datetime.utcnow()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Decision ──────────────────────────────────────────────────────────────────
@app.get("/decision/{symbol}")
def decision(symbol: str):
    symbol = symbol.upper()
    try:
        market_data = get_market_data(symbol)
        news_result = fetch_financial_news(symbol)
        sentiment_result = analyze_social_sentiment(symbol)
        result = final_decision(market_data, news_result, sentiment_result)
        return {"symbol": symbol, **result, "last_updated": datetime.utcnow()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── PDF Report ────────────────────────────────────────────────────────────────
def build_pdf(symbol: str, market_data: dict, analysis: dict, news: list, sentiment: dict, decision_data: dict) -> bytes:
    """Generate a PDF report using reportlab."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
    except ImportError:
        raise RuntimeError("reportlab not installed. Run: pip install reportlab")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                             leftMargin=20*mm, rightMargin=20*mm,
                             topMargin=20*mm, bottomMargin=20*mm)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title", parent=styles["Heading1"], fontSize=20,
                                  textColor=colors.HexColor("#6366f1"), alignment=TA_CENTER)
    h2_style = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13,
                               textColor=colors.HexColor("#6366f1"), spaceBefore=10)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14)
    small_style = ParagraphStyle("Small", parent=styles["Normal"], fontSize=9,
                                  textColor=colors.grey)

    story = []

    # ── Header ──
    story.append(Paragraph(f"SentimentAI — {symbol} Report", title_style))
    IST = timezone(timedelta(hours=5, minutes=30))
    story.append(Paragraph(f"Generated: {datetime.now(IST).strftime('%d %B %Y, %I:%M %p IST')}",
                            ParagraphStyle("sub", parent=small_style, alignment=TA_CENTER)))
    story.append(Spacer(1, 8*mm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#6366f1")))
    story.append(Spacer(1, 6*mm))

    # ── Market Data ──
    story.append(Paragraph("Market Data", h2_style))
    mkt_rows = [
        ["Metric", "Value"],
        ["Current Price", f"${market_data.get('current_price', 'N/A')}"],
        ["EMA 20", f"${round(market_data.get('ema_20', 0), 2)}"],
        ["EMA 50", f"${round(market_data.get('ema_50', 0), 2)}"],
        ["RSI", f"{round(market_data.get('rsi', 0), 1)}"],
        ["Volume", f"{market_data.get('volume', 'N/A'):,}" if isinstance(market_data.get('volume'), int) else str(market_data.get('volume', 'N/A'))],
    ]
    t = Table(mkt_rows, colWidths=[80*mm, 80*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#6366f1")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTSIZE", (0,0), (-1,-1), 10),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.HexColor("#1e1e2e"), colors.HexColor("#16161e")]),
        ("TEXTCOLOR", (0,1), (-1,-1), colors.white),
        ("GRID", (0,0), (-1,-1), 0.5, colors.HexColor("#333350")),
        ("ALIGN", (1,0), (1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("PADDING", (0,0), (-1,-1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 6*mm))

    # ── AI Prediction ──
    story.append(Paragraph("AI Prediction", h2_style))
    direction = analysis.get("price_direction", "N/A")
    confidence = analysis.get("confidence_score", "N/A")
    direction_color = "#22c55e" if "Up" in str(direction) else ("#ef4444" if "Down" in str(direction) else "#eab308")
    story.append(Paragraph(
        f'Direction: <font color="{direction_color}"><b>{direction}</b></font> &nbsp;&nbsp; Confidence: <b>{confidence}%</b>',
        body_style))
    story.append(Spacer(1, 3*mm))
    summary = analysis.get("technical_summary", "")
    if summary:
        story.append(Paragraph(summary, body_style))
    signals = analysis.get("key_signals", [])
    if signals:
        story.append(Spacer(1, 2*mm))
        story.append(Paragraph("Key Signals:", ParagraphStyle("bold", parent=body_style, fontName="Helvetica-Bold")))
        for s in signals:
            story.append(Paragraph(f"• {s}", body_style))
    story.append(Spacer(1, 6*mm))

    # ── Final Decision ──
    story.append(Paragraph("AI Final Decision", h2_style))
    story.append(Paragraph(f"Prediction: <b>{decision_data.get('final_prediction', 'N/A')}</b>", body_style))
    story.append(Paragraph(f"Confidence: <b>{decision_data.get('confidence', 'N/A')}%</b>", body_style))
    story.append(Paragraph(f"Reason: {decision_data.get('reason', 'N/A')}", body_style))
    story.append(Spacer(1, 6*mm))

    # ── Social Sentiment ──
    story.append(Paragraph("Social Sentiment", h2_style))
    story.append(Paragraph(f"Overall: <b>{sentiment.get('overall_sentiment', 'N/A')}</b>", body_style))
    story.append(Paragraph(
        f"Positive: {sentiment.get('positive_percentage', 0)}% &nbsp; "
        f"Neutral: {sentiment.get('neutral_percentage', 0)}% &nbsp; "
        f"Negative: {sentiment.get('negative_percentage', 0)}%",
        body_style))
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph(sentiment.get("summary", ""), body_style))
    topics = sentiment.get("key_topics", [])
    if topics:
        story.append(Spacer(1, 2*mm))
        story.append(Paragraph("Key Topics: " + ", ".join(topics), small_style))
    story.append(Spacer(1, 6*mm))

    # ── News ──
    story.append(Paragraph("Financial News", h2_style))
    for item in news[:5]:
        headline = item.get("headline", "")
        category = item.get("category", "")
        impact = item.get("impact", "Neutral")
        impact_color = "#22c55e" if impact == "Positive" else ("#ef4444" if impact == "Negative" else "#eab308")
        story.append(Paragraph(
            f'<b>{headline}</b> &nbsp; <font color="{impact_color}">[{impact}]</font> &nbsp; <font color="grey">{category}</font>',
            body_style))
        summary_text = item.get("summary", "")
        if summary_text:
            story.append(Paragraph(summary_text, small_style))
        story.append(Spacer(1, 3*mm))

    # ── Footer ──
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Paragraph("This report is AI-generated and for informational purposes only. Not financial advice.",
                            ParagraphStyle("footer", parent=small_style, alignment=TA_CENTER)))

    doc.build(story)
    buf.seek(0)
    return buf.read()


@app.get("/download-report/{symbol}")
def download_report(symbol: str):
    symbol = symbol.upper()
    try:
        market_data = get_market_data(symbol)
        analysis = analyze_market(market_data)
        news_data = fetch_financial_news(symbol)
        sentiment_data = analyze_social_sentiment(symbol)
        decision_data = final_decision(market_data, news_data, sentiment_data)

        pdf_bytes = build_pdf(symbol, market_data, analysis, news_data, sentiment_data, decision_data)

        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{symbol}_AI_Report.pdf"'}
        )
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")
