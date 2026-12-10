import asyncio
import os
from dotenv import load_dotenv
from telethon import TelegramClient
from . import database

async def main():
    load_dotenv()
    async with TelegramClient("data/user",int(os.environ["API_ID"]),os.environ["API_HASH"]) as client:
        print("Authorized:", await client.is_user_authorized())

if __name__ == "__main__":
    asyncio.run(main())
