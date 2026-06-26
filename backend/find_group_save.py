"""
find_group_save.py — Lists Telegram groups and saves them to groups.json
Run this once to discover your GROUP_ID.
Results are saved to backend/groups.json
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat

load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

API_ID       = int(os.getenv("API_ID", "0"))
API_HASH     = os.getenv("API_HASH", "")
PHONE_NUMBER = os.getenv("PHONE_NUMBER", "")
SESSION_NAME = os.getenv("SESSION_NAME", "dollar_tracker")
SESSION_PATH = str(Path(__file__).parent / SESSION_NAME)
OUTPUT_FILE  = Path(__file__).parent / "groups.json"


async def save_groups():
    sys.stdout.write("[START] Connecting...\n")
    sys.stdout.flush()

    async with TelegramClient(SESSION_PATH, API_ID, API_HASH) as client:
        if not await client.is_user_authorized():
            sys.stdout.write("[AUTH] Sending OTP...\n")
            sys.stdout.flush()
            await client.send_code_request(PHONE_NUMBER)
            code = input("[AUTH] Enter OTP: ").strip()
            await client.sign_in(PHONE_NUMBER, code)
            sys.stdout.write("[AUTH] Signed in!\n")
            sys.stdout.flush()

        sys.stdout.write("[INFO] Fetching dialogs...\n")
        sys.stdout.flush()

        groups = []
        async for dialog in client.iter_dialogs():
            entity = dialog.entity
            if isinstance(entity, (Channel, Chat)):
                groups.append({
                    "id":   dialog.id,
                    "name": dialog.name,
                    "type": "Channel" if isinstance(entity, Channel) else "Group",
                })
                sys.stdout.write(f"  Found: {dialog.id} | {dialog.name}\n")
                sys.stdout.flush()

        # Save to JSON file
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(groups, f, ensure_ascii=False, indent=2)

        sys.stdout.write(f"\n[DONE] Saved {len(groups)} groups to groups.json\n")
        sys.stdout.flush()


if __name__ == "__main__":
    asyncio.run(save_groups())
