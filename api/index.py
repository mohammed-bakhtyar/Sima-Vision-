import os
import re
import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify
from flask_cors import CORS
import google.generativeai as genai

app = Flask(__name__)
CORS(app)

# ============================================================
# CONFIGURATION
# ============================================================
TARGET_CHANNEL = os.getenv("TARGET_CHANNEL", "usd_iqd") 
RATE_MIN = 1400
RATE_MAX = 1700

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    gemini_model = genai.GenerativeModel('gemini-flash-latest')
else:
    gemini_model = None

# Fallback tools
NEGATIVE_KEYWORDS = ["امس", "أمس", "البارحة", "سابقا", "توقع", "تحليل", "غدا", "اسبوع", "أسبوع", "شهر", "كانت", "كان", "قديما", "سنه", "سنة"]
RATE_PATTERNS = [
    re.compile(r"100\s*\$\s*[=:]\s*([\d,]+)", re.IGNORECASE),
    re.compile(r"(?:1\s*\$|1\s*USD|دولار|dollar)\s*[=:]\s*([\d,]+)", re.IGNORECASE),
    re.compile(r"\$\s*1\s*[=:]\s*([\d,]+)", re.IGNORECASE),
    re.compile(r"([\d,]+)\s*(?:IQD|دينار|iqd)", re.IGNORECASE),
    re.compile(r"\b(1[4-6]\d{2})\b"),
]

def heuristic_check(text: str) -> bool:
    return not any(kw in text for kw in NEGATIVE_KEYWORDS)

def extract_rate_regex(text: str) -> int:
    normalized = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    for pattern in RATE_PATTERNS:
        match = pattern.search(normalized)
        if match:
            raw_val = match.group(1).replace(",", "")
            try:
                rate = int(raw_val)
                if rate > 100000: rate = rate // 100
                if RATE_MIN <= rate <= RATE_MAX: return rate
            except ValueError:
                continue
    return None

def extract_rate(text: str) -> int:
    if gemini_model:
        prompt = f"""
You are an expert currency rate parser for the Iraqi market.
Determine if the following message announces the CURRENT, LIVE exchange rate for 100 USD to Iraqi Dinars (IQD).
If it's just a greeting, discussion, or an OLD rate, ignore it completely.
If it contains the current valid rate, return ONLY the numerical rate for 1 USD.
Example: "100$=157,000" -> return "1570".
If no valid current rate is found, return exactly "NULL".

Message:
"{text}"

Output ONLY the number or "NULL".
"""
        try:
            response = gemini_model.generate_content(prompt)
            result = response.text.strip().upper()
            if result != "NULL" and result.isdigit():
                rate = int(result)
                if RATE_MIN <= rate <= RATE_MAX: return rate
        except:
            pass
            
    if not heuristic_check(text): return None
    return extract_rate_regex(text)

def scrape_telegram_channel():
    url = f"https://t.me/s/{TARGET_CHANNEL}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=5)
        response.raise_for_status()
    except Exception as e:
        return {"error": f"Failed to fetch Telegram: {str(e)}"}

    soup = BeautifulSoup(response.text, "html.parser")
    messages = soup.find_all("div", class_="tgme_widget_message")
    
    if not messages:
        return {"error": "No messages found. Channel might be private or invalid."}

    # Iterate backwards to find the newest valid rate
    for message in reversed(messages):
        text_div = message.find("div", class_="tgme_widget_message_text")
        if not text_div: continue
        
        for br in text_div.find_all("br"): br.replace_with("\n")
        text = text_div.get_text(strip=True)
        
        rate = extract_rate(text)
        if rate:
            # We found the latest valid rate!
            # Format the timestamp
            time_tag = message.find("time")
            timestamp = time_tag.get("datetime") if time_tag else None
            
            return {
                "rate": rate,
                "raw_message": text,
                "timestamp": timestamp,
                "source": url,
                "stale": False, # Vercel always pulls fresh
                "age_hours": 0
            }
            
    return {"error": "No valid rate found in recent messages."}

@app.route("/api/rate", methods=["GET"])
def get_rate():
    data = scrape_telegram_channel()
    if "error" in data:
        return jsonify(data), 500
    
    # Enable Vercel Edge Caching (cache for 60 seconds)
    response = jsonify(data)
    response.headers["Cache-Control"] = "s-maxage=60, stale-while-revalidate"
    return response

# For local testing
if __name__ == "__main__":
    app.run(port=3001, debug=True)
