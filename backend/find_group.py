"""
find_group.py — Helper script to discover your Telegram GROUP_ID
=================================================================
Run this ONCE to list all groups/channels you are a member of.
Copy the ID of the group you want to monitor and paste it into .env as GROUP_ID.

Usage:
    python backend/find_group.py
"""

import asyncio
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


async def list_groups():
    async with TelegramClient(SESSION_PATH, API_ID, API_HASH) as client:
        if not await client.is_user_authorized():
            await client.send_code_request(PHONE_NUMBER)
            code = input("Enter OTP: ").strip()
            await client.sign_in(PHONE_NUMBER, code)

        print("\n" + "=" * 60, flush=True)
        print(f"{'ID':<20} {'Type':<12} Name", flush=True)
        print("=" * 60, flush=True)

        async for dialog in client.iter_dialogs():
            entity = dialog.entity
            if isinstance(entity, (Channel, Chat)):
                entity_type = "Channel" if isinstance(entity, Channel) else "Group"
                line = f"{dialog.id:<20} {entity_type:<12} {dialog.name}"
                print(line, flush=True)
                sys.stdout.flush()

        print("=" * 60, flush=True)
        print("\nDone! Copy the ID of your target group into .env as GROUP_ID", flush=True)
        sys.stdout.flush()


if __name__ == "__main__":
    asyncio.run(list_groups())
