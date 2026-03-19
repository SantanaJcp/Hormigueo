"""APScheduler wrapper for weekly/daily jobs."""
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime

logger = logging.getLogger(__name__)


class BotScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler(timezone="America/Santo_Domingo")

    def add_weekly_summary(self, callback, chat_ids: list[int], app_ref):
        """Fire every Monday at 08:00 AST. app_ref is a weakref to the Application."""
        import weakref
        app_weak = weakref.ref(app_ref)
        async def wrapped():
            app = app_weak()
            if app:
                for chat_id in chat_ids:
                    await callback(chat_id, app)
        for chat_id in chat_ids:
            self.scheduler.add_job(
                wrapped,
                CronTrigger(day_of_week="mon", hour=8, minute=0, timezone="America/Santo_Domingo"),
                id=f"weekly_summary_{chat_id}",
                replace_existing=True,
            )
        logger.info(f"Weekly summary scheduled for chat IDs: {chat_ids}")

    def add_daily_burn_check(self, callback, app_ref):
        """Fire every day at 20:00 AST."""
        import weakref
        app_weak = weakref.ref(app_ref)
        async def wrapped():
            app = app_weak()
            if app:
                await callback(app)
        self.scheduler.add_job(
            wrapped,
            CronTrigger(hour=20, minute=0, timezone="America/Santo_Domingo"),
            id="daily_burn_check",
            replace_existing=True,
        )
        logger.info("Daily burn rate check scheduled for 20:00 AST")

    def start(self):
        self.scheduler.start()
        logger.info("Scheduler started")

    def shutdown(self):
        self.scheduler.shutdown()
        logger.info("Scheduler stopped")