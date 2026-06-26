"""
API Server — USD/IQD Rate Tracker
===================================
A minimal Flask server that exposes the latest exchange rate
stored in rate.json. Includes a staleness flag and health endpoint.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # Allow all cross-origin requests (needed by the frontend)

import os

# ============================================================
# CONFIGURABLE CONSTANTS
# ============================================================
RATE_FILE        = Path(__file__).parent / "rate.json"
STALE_THRESHOLD  = 2     # hours — rate is considered stale after this
PORT             = int(os.environ.get("PORT", 3001))
# ============================================================


@app.route("/rate", methods=["GET"])
def get_rate():
    """
    Return the latest USD/IQD rate.

    Response fields:
      rate        — integer IQD value
      raw_message — original Telegram message
      timestamp   — ISO-8601 string of when rate was saved
      source      — always "telegram"
      sender_id   — Telegram user ID of the sender
      stale       — true if rate is older than STALE_THRESHOLD hours
      age_hours   — how many hours ago the rate was recorded
    """

    # ── Case 1: rate.json doesn't exist yet ───────────────────
    if not RATE_FILE.exists():
        return jsonify({
            "error": "No rate available yet. Waiting for first Telegram message.",
            "stale": True,
        }), 503

    # ── Case 2: read and parse rate.json ──────────────────────
    try:
        with open(RATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        return jsonify({"error": f"Could not read rate file: {e}", "stale": True}), 500

    # ── Staleness check ───────────────────────────────────────
    try:
        rate_time = datetime.fromisoformat(data["timestamp"])
        age_hours = (datetime.now(timezone.utc) - rate_time).total_seconds() / 3600
        data["stale"]     = age_hours > STALE_THRESHOLD
        data["age_hours"] = round(age_hours, 2)
    except (KeyError, ValueError):
        # If timestamp is missing or malformed, treat as stale
        data["stale"]     = True
        data["age_hours"] = None

    return jsonify(data)


import threading
import time
from telegram_listener import scrape_telegram_channel, SCRAPE_INTERVAL

# Start the scraper in a background thread
def run_scraper_loop():
    print(f"[BACKGROUND] Starting anonymous scraper thread...")
    while True:
        try:
            scrape_telegram_channel()
        except Exception as e:
            print(f"[BACKGROUND ERROR] Scraper thread error: {e}")
        time.sleep(SCRAPE_INTERVAL)

scraper_thread = threading.Thread(target=run_scraper_loop, daemon=True)
scraper_thread.start()

@app.route("/health", methods=["GET"])
def health():
    """Simple health-check endpoint. Returns 200 if the server is running."""
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    print(f"[SERVER] USD/IQD Rate API running on http://localhost:{PORT}")
    print(f"[SERVER] Endpoints: GET /rate  |  GET /health")
    app.run(host="0.0.0.0", port=PORT, debug=False)
