import os

from dotenv import load_dotenv
from pyrogram import Client

load_dotenv()

TG_API_ID = os.getenv("API_ID")
TG_API_HASH = os.getenv("API_HASH")
TG_BOT_TOKEN = os.getenv("BOT_TOKEN")

bot = Client(
    "superfasttb_bot", api_id=TG_API_ID, api_hash=TG_API_HASH, bot_token=TG_BOT_TOKEN
)
bot.run()
