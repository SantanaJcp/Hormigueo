import pytest
from unittest.mock import MagicMock, AsyncMock
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from bot.services.scheduler import BotScheduler

def test_add_daily_burn_check_adds_job():
    scheduler = BotScheduler()
    mock_callback = AsyncMock()
    mock_app = MagicMock()
    scheduler.add_daily_burn_check(mock_callback, mock_app)
    job = scheduler.scheduler.get_job("daily_burn_check")
    assert job is not None

def test_add_weekly_summary_adds_jobs():
    scheduler = BotScheduler()
    mock_callback = AsyncMock()
    mock_app = MagicMock()
    scheduler.add_weekly_summary(mock_callback, [111, 222], mock_app)
    job1 = scheduler.scheduler.get_job("weekly_summary_111")
    job2 = scheduler.scheduler.get_job("weekly_summary_222")
    assert job1 is not None
    assert job2 is not None