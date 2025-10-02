import os
from dotenv import load_dotenv

load_dotenv()

BINANCE_API_KEY      = os.getenv("BINANCE_API_KEY")
BINANCE_API_SECRET   = os.getenv("BINANCE_API_SECRET")
TESTNET              = os.getenv("BINANCE_FUTURES_TESTNET", "true").lower() == "true"
RISK_PCT             = float(os.getenv("RISK_PCT", "1.0"))
TELEGRAM_BOT_TOKEN   = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID     = os.getenv("TELEGRAM_CHAT_ID")
WEBHOOK_SECRET       = os.getenv("WEBHOOK_SECRET")  # boleh None
DB_URL               = os.getenv("DB_URL", "sqlite:///./bot.db")
