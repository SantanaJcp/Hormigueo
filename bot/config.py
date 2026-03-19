"""Settings from environment variables."""
import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
GOOGLE_SHEETS_ID = os.getenv("GOOGLE_SHEETS_ID", "")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
ALLOWED_USER_IDS = [int(u) for u in os.getenv("ALLOWED_USER_IDS", "").split(",") if u]
ADMIN_USER_ID = int(os.getenv("ADMIN_USER_ID", "0"))
TIMEZONE = os.getenv("TIMEZONE", "America/Santo_Domingo")  # AST = UTC-4
LOCALE = os.getenv("LOCALE", "es_DO")  # Spanish, Dominican
DEFAULT_ALERT_THRESHOLDS = [0.70, 0.90, 1.00]  # 70%, 90%, 100%
SCHEDULER_MORNING_HOUR = 8   # Monday summary
SCHEDULER_NIGHT_HOUR = 20    # Daily burn rate check