"""Weekly summary handler + on-demand /resumen."""
import logging
from datetime import datetime

from telegram import Update
from telegram.ext import ContextTypes

from bot.services.sheets import SheetsService
from bot.services.alerts import AlertEngine

logger = logging.getLogger(__name__)


class SummaryHandler:
    def __init__(self, sheets_service: SheetsService, alert_engine: AlertEngine):
        self.sheets = sheets_service
        self.alerts = alert_engine

    async def handle_resumen(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        from calendar import monthrange
        budgets = self.sheets.load_budgets()
        spends = self.sheets.get_spends_this_month()

        if not budgets:
            await update.message.reply_text("No pude cargar los datos.")
            return

        # Build budget state
        budget_map = {b.category: b for b in budgets}
        spent_map: dict[str, float] = {}
        for s in spends:
            spent_map[s.category] = spent_map.get(s.category, 0) + s.amount

        for cat, spent in spent_map.items():
            if cat in budget_map:
                budget_map[cat].spent = spent

        # Month totals
        total_budget = sum(b.monthly_limit for b in budgets)
        total_spent = sum(spent_map.values())
        pct = int((total_spent / total_budget) * 100) if total_budget else 0
        now = datetime.now()
        days_in_month = monthrange(now.year, now.month)[1]

        msg = [
            f"📅 *Resumen — {now.strftime('%B %Y')}*\n",
            f"Gastado: RD$ {total_spent:,.0f} / {total_budget:,.0f} ({pct}%)",
            f"Día {now.day} de {days_in_month}",
        ]

        # Top over-budget categories
        over = [(b.category, b.spent, b.monthly_limit)
                for b in budget_map.values() if b.is_over_budget()]
        if over:
            msg.append("\n🔴 *Sobre presupuesto:*")
            for cat, spent, limit in sorted(over, key=lambda x: x[1] / x[2], reverse=True):
                msg.append(f"  {cat}: RD$ {spent:,.0f} / {limit:,.0f}")
        else:
            msg.append("\n🟢 Dentro del presupuesto")

        # Flagged from alerts
        threshold_alerts = self.alerts.check_threshold_alerts(list(budget_map.values()))
        if threshold_alerts:
            msg.append(f"\n⚠️ *Alertas ({len(threshold_alerts)}):*")
            for a in threshold_alerts:
                msg.append(f"  {a.message}")

        await update.message.reply_text("\n".join(msg), parse_mode="Markdown")