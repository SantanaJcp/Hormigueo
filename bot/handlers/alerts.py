"""Alert status and threshold override handler."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.services.sheets import SheetsService
from bot.services.alerts import AlertEngine


class AlertsHandler:
    def __init__(self, sheets_service: SheetsService, alert_engine: AlertEngine):
        self.sheets = sheets_service
        self.alerts = alert_engine

    async def handle_alert_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        budgets = self.sheets.load_budgets()
        if not budgets:
            await update.message.reply_text("No pude cargar los presupuestos.")
            return

        spends = self.sheets.get_spends_this_month()
        spent_map = {s.category: 0.0 for s in spends}
        for s in spends:
            spent_map[s.category] = spent_map.get(s.category, 0) + s.amount

        for b in budgets:
            b.spent = spent_map.get(b.category, 0)

        lines = ["🔔 *Estado de Alertas*\n"]
        threshold_alerts = self.alerts.check_threshold_alerts(budgets)

        if not threshold_alerts:
            lines.append("Sin alertas activas. ¡Vas bien!")
        else:
            for a in threshold_alerts:
                lines.append(a.message)

        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

    async def handle_set_threshold(self, update: Update, text: str):
        """Handle 'Alerta categoria 80%' — set custom threshold."""
        parts = text.lower().split()
        if len(parts) < 3:
            await update.message.reply_text(
                "Usa: `Alerta [categoría] [porcentaje]`\nEjemplo: `Alerta super 80`",
                parse_mode="Markdown",
            )
            return

        category = parts[1]
        try:
            pct = int(parts[2].replace("%", "")) / 100
        except ValueError:
            await update.message.reply_text("Porcentaje inválido.")
            return

        budgets = self.sheets.load_budgets()
        matched = [b for b in budgets if category in b.category.lower()]
        if not matched:
            await update.message.reply_text(f"No encontré la categoría: {category}")
            return

        matched[0].alert_thresholds = [pct]
        # Persist to sheets
        self.sheets.update_budget_threshold(matched[0].category, pct)
        await update.message.reply_text(
            f"✅ Umbral de alerta para *{matched[0].category}* "
            f"actualizado a {int(pct * 100)}%",
            parse_mode="Markdown",
        )