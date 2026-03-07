import json
import re
from gemini import ask_gemini


def technical_decision(market_data):
    """
    Pure graph-based decision logic.
    """

    price = market_data.get("current_price", 0)
    ema20 = market_data.get("ema_20", 0)
    ema50 = market_data.get("ema_50", 0)
    rsi = market_data.get("rsi", 50)

    score = 0

    # Trend logic
    if ema20 > ema50:
        score += 1
    elif ema20 < ema50:
        score -= 1

    # Price above/below trend
    if price > ema20:
        score += 1
    elif price < ema20:
        score -= 1

    # RSI logic
    if rsi > 60:
        score += 1
    elif rsi < 40:
        score -= 1

    # Final direction
    if score >= 2:
        direction = "UP"
        confidence = 70 + (score * 5)
    elif score <= -2:
        direction = "DOWN"
        confidence = 70 + (abs(score) * 5)
    else:
        direction = "NEUTRAL"
        confidence = 50

    confidence = max(0, min(100, confidence))

    return direction, confidence


def extract_json(raw_text):
    """
    Extract JSON safely from LLM response.
    """
    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if not match:
        raise ValueError("No JSON found")
    return json.loads(match.group())


def final_decision(market_data, news_result, sentiment_result):

    # Step 1: Technical base decision (graph-driven)
    base_direction, base_confidence = technical_decision(market_data)

    # Step 2: Ask Gemini ONLY for reasoning refinement
    prompt = f"""
You are a hedge fund analyst.

Technical signal:
Direction: {base_direction}
Confidence: {base_confidence}

News analysis:
{news_result}

Social sentiment:
{sentiment_result}

Adjust confidence slightly if news/sentiment strongly confirms or contradicts the technical signal.

Respond ONLY with JSON.

Format:
{{
  "final_prediction": "UP | DOWN | NEUTRAL",
  "confidence": number between 0 and 100,
  "reason": "Short professional explanation"
}}
"""

    raw = ask_gemini(prompt)

    try:
        parsed = extract_json(raw)

        final_prediction = parsed.get("final_prediction", base_direction)
        confidence = parsed.get("confidence", base_confidence)
        reason = parsed.get("reason", "Based on technical indicators.")

        # Clamp confidence
        confidence = max(0, min(100, int(float(str(confidence).replace("%", "")))))

        return {
            "final_prediction": final_prediction,
            "confidence": confidence,
            "reason": reason
        }

    except Exception:
        # Fallback to pure technical decision
        return {
            "final_prediction": base_direction,
            "confidence": base_confidence,
            "reason": "Prediction based on technical indicators (EMA & RSI)."
        }