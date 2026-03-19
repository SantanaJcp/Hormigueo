import os
from dotenv import load_dotenv

def test_config_loads_env_vars(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token_123")
    monkeypatch.setenv("GOOGLE_SHEETS_ID", "sheet_id_456")
    monkeypatch.setenv("ALLOWED_USER_IDS", "111,222")
    # reload config
    import importlib
    import bot.config
    importlib.reload(bot.config)
    assert bot.config.TELEGRAM_BOT_TOKEN == "test_token_123"
    assert bot.config.GOOGLE_SHEETS_ID == "sheet_id_456"
    assert bot.config.ALLOWED_USER_IDS == [111, 222]