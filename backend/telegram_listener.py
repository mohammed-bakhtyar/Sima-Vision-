"""
Telegram Web Scraper — USD/IQD Rate Tracker
=============================================
Scrapes a public Telegram channel's web preview anonymously
(e.g., https://t.me/s/channel_name) using requests and BeautifulSoup.
Zero accounts, zero sessions, 100% safe.
"""

import os
import json
import time
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load .env
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

import google.generativeai as genai

# ============================================================
# CONFIGURATION
# ============================================================
TARGET_CHANNEL = os.getenv("TARGET_CHANNEL", "exchange_iraq") # Replace with the actual channel name
RATE_MIN = 1400
RATE_MAX = 1700
SCRAPE_INTERVAL = 60  # seconds between scrapes
OUTPUT_FILE = Path(__file__).parent / "rate.json"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    gemini_model = genai.GenerativeModel('gemini-flash-latest')
else:
    gemini_model = None

# We keep track of the last processed message ID to avoid redundant saves
last_processed_id = None

# Negative keywords for heuristic fallback
NEGATIVE_KEYWORDS = [
    "امس", "أمس", "البارحة", "سابقا", "توقع", "تحليل", "غدا", "اسبوع", "أسبوع",
    "شهر", "كانت", "كان", "قديما", "سنه", "سنة"
]

def heuristic_check(text: str) -> bool:
    for kw in NEGATIVE_KEYWORDS:
        if kw in text:
            return False
    return True

import re
RATE_PATTERNS = [
    re.compile(r"100\s*\$\s*[=:]\s*([\d,]+)", re.IGNORECASE),
    re.compile(r"(?:1\s*\$|1\s*USD|دولار|dollar)\s*[=:]\s*([\d,]+)", re.IGNORECASE),
    re.compile(r"\$\s*1\s*[=:]\s*([\d,]+)", re.IGNORECASE),
    re.compile(r"([\d,]+)\s*(?:IQD|دينار|iqd)", re.IGNORECASE),
    re.compile(r"\b(1[4-6]\d{2})\b"),
]

def convert_arabic_numerals(text: str) -> str:
    return text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))

def extract_rate_regex(text: str) -> int:
    normalized = convert_arabic_numerals(text)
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
    """Extract rate using Gemini (Primary) or Regex (Fallback)"""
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
        except Exception as e:
            print(f"[AI PARSER ERROR] Falling back to heuristic regex. Error: {e}")
            
    # Fallback
    if not heuristic_check(text): return None
    return extract_rate_regex(text)

def save_rate(rate: int, raw_message: str, msg_id: str) -> None:
    timestamp = datetime.now().isoformat(timespec="seconds")
    payload = {
        "rate": rate,
        "raw_message": raw_message,
        "timestamp": timestamp,
        "source": f"t.me/s/{TARGET_CHANNEL}",
        "sender_id": TARGET_CHANNEL,
        "msg_id": msg_id
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"[RATE SAVED] {rate} IQD/USD at {timestamp} (MsgID: {msg_id})")

def scrape_telegram_channel():
    """Scrape the public web preview of the Telegram channel."""
    global last_processed_id
    url = f"https://t.me/s/{TARGET_CHANNEL}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
    except Exception as e:
        print(f"[ERROR] Failed to fetch {url}: {e}")
        return

    soup = BeautifulSoup(response.text, "html.parser")
    # Telegram web preview messages are wrapped in .tgme_widget_message
    messages = soup.find_all("div", class_="tgme_widget_message")
    
    if not messages:
        print("[WARNING] No messages found. Is the channel public?")
        return

    # Process the latest message (last one in the DOM)
    latest_message = messages[-1]
    msg_id = latest_message.get("data-post", "")
    
    if msg_id == last_processed_id:
        return # Already processed this message

    # Extract text from the message body
    text_div = latest_message.find("div", class_="tgme_widget_message_text")
    if not text_div:
        # Some messages are just images without text
        last_processed_id = msg_id
        return

    # Replace <br> with newlines for better parsing
    for br in text_div.find_all("br"):
        br.replace_with("\n")
    
    text = text_div.get_text(strip=True)
    
    # Process it
    rate = extract_rate(text)
    if rate:
        save_rate(rate, text, msg_id)
        last_processed_id = msg_id
    else:
        # Mark as processed even if it doesn't contain a valid rate so we don't spam AI
        last_processed_id = msg_id

if __name__ == "__main__":
    print(f"[START] Anonymous Scraper running for t.me/s/{TARGET_CHANNEL}")
    while True:
        scrape_telegram_channel()
        time.sleep(SCRAPE_INTERVAL)
