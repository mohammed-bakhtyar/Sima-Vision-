"""
get_group_ids.py — Get Telegram group IDs from usernames
Saves results to backend/group_ids.json
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

API_ID       = int(os.getenv("API_ID", "0"))
API_HASH     = os.getenv("API_HASH", "")
SESSION_NAME = os.getenv("SESSION_NAME", "dollar_tracker")
SESSION_PATH = str(Path(__file__).parent / SESSION_NAME)
OUTPUT_FILE  = Path(__file__).parent / "group_ids.json"

# Groups to look up
USERNAMES = ["PMCgroup", "bazari_dolaraka"]


async def get_ids():
    async with TelegramClient(SESSION_PATH, API_ID, API_HASH) as client:
        results = []
        for username in USERNAMES:
            try:
                entity = await client.get_entity(username)
                info = {"username": username, "id": entity.id, "title": entity.title}
                results.append(info)
                sys.stdout.write(f"[OK] @{username} → ID: {entity.id} | Name: {entity.title}\n")
                sys.stdout.flush()
            except Exception as e:
                sys.stdout.write(f"[ERR] @{username} → {e}\n")
                sys.stdout.flush()

        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        sys.stdout.write(f"\n[DONE] Results saved to group_ids.json\n")
        sys.stdout.flush()


if __name__ == "__main__":
    asyncio.run(get_ids())
