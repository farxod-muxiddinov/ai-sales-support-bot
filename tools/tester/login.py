"""One-time interactive login of the Telegram TEST account (run via setup_tester.bat).

You type the API ID, API hash, phone number and the login code here, in your
own terminal. They are stored only on this computer (tester.env, tester.session).
"""

from __future__ import annotations

import asyncio
import getpass
import sys
from pathlib import Path

from telethon import TelegramClient

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CREDS_FILE, SESSION_FILE, load_creds, save_creds  # noqa: E402


def ask_creds() -> tuple[int, str]:
    if CREDS_FILE.exists():
        again = input("Saved API ID/hash found. Use them? [Y/n]: ").strip().lower()
        if again in ("", "y", "yes", "ha"):
            return load_creds()
    print("\nGet them at https://my.telegram.org -> API development tools.")
    while True:
        raw_id = input("API ID (digits): ").strip()
        if raw_id.isdigit():
            break
        print("API ID must be digits only.")
    api_hash = getpass.getpass("API hash (hidden while typing): ").strip()
    if len(api_hash) < 20:
        raise SystemExit("That API hash looks too short. Run the setup again.")
    save_creds(int(raw_id), api_hash)
    return int(raw_id), api_hash


async def main() -> None:
    api_id, api_hash = ask_creds()
    client = TelegramClient(str(SESSION_FILE), api_id, api_hash)
    await client.start(
        phone=lambda: input("Phone number of the TEST account (e.g. +998901234567): ").strip(),
        code_callback=lambda: input("Login code Telegram sent you: ").strip(),
        password=lambda: getpass.getpass("2FA password (hidden, if you set one): "),
    )
    me = await client.get_me()
    await client.disconnect()
    print("\n=================================================")
    print(f" Logged in as: {me.first_name} (@{me.username or '-'})")
    print(f" Telegram ID : {me.id}")
    print("=================================================")
    print(" Add this ID to ADMIN_IDS in .env (comma-separated),")
    print(" then tell Claude: 'tayyor'.")


if __name__ == "__main__":
    asyncio.run(main())
