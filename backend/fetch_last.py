import asyncio
import json
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient

from telegram_listener import extract_rate

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

API_ID       = int(os.getenv("API_ID", "0"))
API_HASH     = os.getenv("API_HASH", "")
GROUP_IDS    = [int(g.strip()) for g in os.getenv("GROUP_IDS", "").split(",") if g.strip()]
SESSION_NAME = os.getenv("SESSION_NAME", "dollar_tracker")
SESSION_PATH = str(Path(__file__).parent / SESSION_NAME)
OUTPUT_FILE  = Path(__file__).parent / "rate.json"


async def fetch_last_rate():
    async with TelegramClient(SESSION_PATH, API_ID, API_HASH) as client:
        for group_id in GROUP_IDS:
            try:
                # Fetch the last 20 messages to find the most recent valid rate
                async for message in client.iter_messages(group_id, limit=20):
                    if not message.raw_text:
                        continue
                    
                    print("--- MESSAGE ---")
                    print(message.raw_text)
                    print("---------------")
                    
                    rate = extract_rate(message.raw_text)
                    if rate:
                        print(f"Found rate {rate} in group {group_id}")
                        payload = {
                            "rate":        rate,
                            "raw_message": message.raw_text,
                            "timestamp":   message.date.isoformat(),
                            "source":      "telegram (history)",
                            "sender_id":   message.sender_id,
                        }
                        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                            json.dump(payload, f, ensure_ascii=False, indent=2)
                        return
            except Exception as e:
                print(f"Error fetching from {group_id}: {e}")
                
        print("No rate found in recent history.")

if __name__ == "__main__":
    asyncio.run(fetch_last_rate())
