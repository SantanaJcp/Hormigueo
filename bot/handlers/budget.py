"""Budget query handler — show budgets, query spending by category."""
import logging
from datetime import datetime

from telegram import Update
from telegram.ext import ContextTypes

from bot.services.sheets import SheetsService

logger = logging.getLogger(__name__)


class BudgetHandler:
    def __init__(self, sheets_service: SheetsService):
        self.sheets = sheets_service

    async def handle_presupuesto(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        budgets = self.sheets.load_budgets()
        if not budgets:
            await update.message.reply_text("No pude cargar los presupuestos.")
            return

        spends = self.sheets.get_spends_this_month()
        # Aggregate spends by category
        spent_map: dict[str, float] = {}
        for s in spends:
            spent_map[s.category] = spent_map.get(s.category, 0) + s.amount

        lines = [f"📊 *Presupuestos — {datetime.now().strftime('%B %Y')}*\n"]
        for b in budgets:
            spent = spent_map.get(b.category, 0)
            pct = int((spent / b.monthly_limit) * 100) if b.monthly_limit else 0
            bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
            status = "🟢" if pct < 70 else "🟡" if pct < 100 else "🔴"
            lines.append(
                f"{status} {b.category}: {spent:,.0f}/{b.monthly_limit:,.0f} "
                f"RD$ ({pct}%) {bar}"
            )

        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    async def handle_query(self, update: Update, text: str):
        """Handle 'Qué he gastado en X?' style queries."""
        spends = self.sheets.get_spends_this_month(person=update.message.from_user.first_name)
        # Parse category from text
        category = text.lower()
        for keyword in ["en ", "de "]:
            if keyword in text.lower():
                category = text.lower().split(keyword)[-1].strip().rstrip("?")
                break

        filtered = [s for s in spends if category in s.category.lower()]
        total = sum(s.amount for s in filtered)
        now = datetime.now()
        await update.message.reply_text(
            f"📝 *{category.title()} — {now.strftime('%B %Y')}*\n\n"
            f"Total: RD$ {total:,.0f}\n"
            f"Transacciones: {len(filtered)}",
            parse_mode="Markdown",
        )