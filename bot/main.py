# bot/main.py
"""Entry point — sets up dispatcher and starts polling."""
import logging
import os
import sys

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
)

from bot.config import (
    TELEGRAM_BOT_TOKEN,
    ALLOWED_USER_IDS,
    ADMIN_USER_ID,
)
from bot.services.parser import SpendParser
from bot.services.sheets import SheetsService
from bot.services.alerts import AlertEngine
from bot.services.scheduler import BotScheduler
from bot.handlers.spend import SpendHandler
from bot.handlers.budget import BudgetHandler
from bot.handlers.summary import SummaryHandler
from bot.handlers.alerts import AlertsHandler
from bot.handlers.redistribution import RedistributionHandler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)
load_dotenv()


class BudgetBot:
    def __init__(self):
        self.app = None  # set in run()
        self.sheets = SheetsService(
            sheets_id=os.getenv("GOOGLE_SHEETS_ID", ""),
            credentials_file=os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json"),
        )
        # Load categories from sheets budgets
        budgets = self.sheets.load_budgets()
        categories = [type("Category", (), {
            "name": b.category,
            "aliases": [],
            "alert_thresholds": [b.alert_threshold],
            "is_active": True,
            "matches": lambda self, text, cat=b.category: cat.lower() in text.lower()
        })() for b in budgets]

        self.parser = SpendParser(categories)
        self.alert_engine = AlertEngine()
        self.scheduler = BotScheduler()

        self.spend_handler = SpendHandler(self.parser, self.sheets)
        self.budget_handler = BudgetHandler(self.sheets)
        self.summary_handler = SummaryHandler(self.sheets, self.alert_engine)
        self.alerts_handler = AlertsHandler(self.sheets, self.alert_engine)
        self.redist_handler = RedistributionHandler(self.sheets)

    def _auth_filter(self, update: Update):
        """Whitelist check — only Santana and Nathaly."""
        return update.message.from_user.id in ALLOWED_USER_IDS

    async def _dispatch(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Route messages to appropriate handler."""
        if not self._auth_filter(update):
            await update.message.reply_text("No tienes acceso a este bot.")
            return

        text = update.message.text.strip().lower()

        # Handle pending spend (unknown category clarification) before routing
        if context.user_data.get("pending_spend"):
            await self.spend_handler.handle(update, context)
            return

        # Command handlers
        if text.startswith("/gasto"):
            await self.spend_handler.handle(update, context)
        elif text == "resumen":
            await self.summary_handler.handle_resumen(update, context)
        elif text == "presupuesto":
            await self.budget_handler.handle_presupuesto(update, context)
        elif text.startswith("qué he gastado en") or text.startswith("que he gastado en"):
            await self.budget_handler.handle_query(update, update.message.text)
        elif text.startswith("alerta") and "alerta" in text:
            if text == "alerta":
                await self.alerts_handler.handle_alert_status(update, context)
            else:
                await self.alerts_handler.handle_set_threshold(update, update.message.text)
        elif text.strip() == "semanal":
            # Send only to the requesting user (private), not broadcast
            await self._send_weekly_summary(update.message.chat_id, self.app)
        elif "redistribuir" in text:
            await self.redist_handler.handle_redistribute(update, context)
        elif text.lower().startswith("mover"):
            await self.redist_handler.handle_move(update, update.message.text, app=self.app)
        elif "ayuda" in text or text in ("help", "/help", "/start"):
            await self.spend_handler.handle(update, context)
        else:
            # Default: try natural language spend parsing
            await self.spend_handler.handle(update, context)

    async def _send_weekly_summary(self, chat_id: int, app: Application):
        """Callback for APScheduler — send full Monday 08:00 summary."""
        budgets = self.sheets.load_budgets(force_refresh=True)
        all_spends = self.sheets.get_spends_this_month()
        from datetime import datetime
        from calendar import monthrange
        now = datetime.now()
        days_in_month = monthrange(now.year, now.month)[1]

        # Separate this week vs last week (ISO week)
        current_week = now.isocalendar()[1]
        this_week_spends = [s for s in all_spends if s.timestamp.isocalendar()[1] == current_week]

        # Week-over-week: get previous week's spends from sheet
        prev_week_spends = [s for s in all_spends
                            if s.timestamp.isocalendar()[1] == current_week - 1]

        total_this_week = sum(s.amount for s in this_week_spends)
        total_prev_week = sum(s.amount for s in prev_week_spends)
        wow_diff = total_this_week - total_prev_week

        # Build budget map with spend totals
        spent_map = {}
        for s in all_spends:
            spent_map[s.category] = spent_map.get(s.category, 0) + s.amount
        for b in budgets:
            b.spent = spent_map.get(b.category, 0)

        total_budget = sum(b.monthly_limit for b in budgets)
        total_spent = sum(spent_map.values())
        pct = int((total_spent / total_budget) * 100) if total_budget else 0
        projected = (total_spent / now.day) * days_in_month if now.day > 0 else 0

        # Top 3 over/under budget
        sorted_budgets = sorted(budgets, key=lambda x: x.spent_ratio, reverse=True)
        over = [b for b in sorted_budgets if b.is_over_budget()][:3]
        under = [b for b in sorted_budgets if not b.is_over_budget()][-3:]

        # Redistribution suggestions
        over_total = sum(b.spent - b.monthly_limit for b in over)
        under_headroom = {b.category: b.monthly_limit - b.spent
                          for b in budgets if not b.is_over_budget() and b.spent < b.monthly_limit}

        msg = [
            f"📊 *Resumen Semanal — {now.strftime('%d %b')}\n*",
            f"__Semana {current_week} vs {current_week - 1}__\n",
            f"Esta semana: RD$ {total_this_week:,.0f}",
            f"Semana pasada: RD$ {total_prev_week:,.0f} ({'+' if wow_diff > 0 else ''}{wow_diff:,.0f})",
            "",
            f"*Mes hasta ahora ({now.day}/{days_in_month} días):*",
            f"Gastado: RD$ {total_spent:,.0f} / {total_budget:,.0f} ({pct}%)",
            f"Proyectado mes: RD$ {projected:,.0f}",
        ]

        if over:
            msg.append("\n🔴 *Sobre presupuesto:*")
            for b in over:
                excess = b.spent - b.monthly_limit
                msg.append(f"  {b.category}: RD$ {b.spent:,.0f}/{b.monthly_limit:,.0f} (+{excess:,.0f})")
        if under:
            msg.append("\n🟢 *Con espacio:*")
            for b in under:
                headroom = b.monthly_limit - b.spent
                msg.append(f"  {b.category}: {headroom:,.0f} RD$ libre")

        if over_total > 0 and under_headroom:
            msg.append(f"\n🔄 *Redistribución:* RD$ {over_total:,.0f} en exceso, RD$ {sum(under_headroom.values()):,.0f} disponible")

        await app.bot.send_message(chat_id=chat_id, text="\n".join(msg), parse_mode="Markdown")
        logger.info(f"Weekly summary sent to {chat_id}")

    async def _daily_burn_check(self, app: Application):
        """Callback for APScheduler — check burn rates and send alerts to all users."""
        from calendar import monthrange
        from datetime import datetime
        budgets = self.sheets.load_budgets(force_refresh=True)
        spends = self.sheets.get_spends_this_month()
        now = datetime.now()
        days_in_month = monthrange(now.year, now.month)[1]

        # Monthly alert reset: check if it's the 1st day and reset all alert states
        if now.day == 1:
            for b in budgets:
                b.reset_alerts()
            logger.info("Monthly alert thresholds reset")

        spent_map = {}
        for s in spends:
            spent_map[s.category] = spent_map.get(s.category, 0) + s.amount
        for b in budgets:
            b.spent = spent_map.get(b.category, 0)

        all_alerts = []
        for b in budgets:
            burn_alerts = self.alert_engine.check_burn_rate(b, now.day, days_in_month)
            overspend_alerts = self.alert_engine.predict_overspend(b, now.day, days_in_month)
            all_alerts.extend(burn_alerts)
            all_alerts.extend(overspend_alerts)

        for chat_id in ALLOWED_USER_IDS:
            if all_alerts:
                msg_lines = ["🔥 *Alertas de Ritmo*\n"]
                for a in all_alerts:
                    msg_lines.append(a.message)
                await app.bot.send_message(chat_id=chat_id, text="\n".join(msg_lines), parse_mode="Markdown")
                logger.info(f"Burn rate alerts sent to {chat_id}")

    def run(self):
        app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        self.app = app  # store for use in _dispatch and callbacks

        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._dispatch))

        # Schedule jobs
        self.scheduler.add_daily_burn_check(self._daily_burn_check, app)
        self.scheduler.add_weekly_summary(self._send_weekly_summary, ALLOWED_USER_IDS, app)
        self.scheduler.start()

        logger.info("Bot starting...")
        app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    BudgetBot().run()