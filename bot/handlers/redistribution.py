"""Emergency fund redistribution handler."""
import re
from telegram import Update
from telegram.ext import ContextTypes

from bot.services.sheets import SheetsService
from bot.config import ALLOWED_USER_IDS


class RedistributionHandler:
    def __init__(self, sheets_service: SheetsService):
        self.sheets = sheets_service

    async def handle_redistribute(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        budgets = self.sheets.load_budgets()
        spends = self.sheets.get_spends_this_month()

        spent_map: dict[str, float] = {}
        for s in spends:
            spent_map[s.category] = spent_map.get(s.category, 0) + s.amount

        for b in budgets:
            b.spent = spent_map.get(b.category, 0)

        over = {b.category: b.spent - b.monthly_limit
                for b in budgets if b.is_over_budget()}
        under = {b.category: b.monthly_limit - b.spent
                 for b in budgets if not b.is_over_budget() and b.spent < b.monthly_limit}

        if not over:
            await update.message.reply_text(
                "No hay categorías sobre presupuesto. ¡Nada que redistribuir! 🟢"
            )
            return

        msg = ["🔄 *Redistribución de Fondos*\n"]
        msg.append("*Sobre presupuesto:*")
        for cat, excess in over.items():
            msg.append(f"  {cat}: RD$ {excess:,.0f} de exceso")

        total_available = sum(under.values())
        msg.append(f"\n*Disponible para mover:* RD$ {total_available:,.0f}")
        msg.append("\n*Con headroom:*")
        for cat, headroom in sorted(under.items(), key=lambda x: x[1], reverse=True):
            matched_budget = next((b for b in budgets if b.category == cat), None)
            pct = int((headroom / matched_budget.monthly_limit) * 100) if matched_budget and matched_budget.monthly_limit else 0
            msg.append(f"  {cat}: RD$ {headroom:,.0f} disponible ({pct}%)")

        msg.append("\n\nPara mover fondos, escribe:")
        msg.append("`Mover [monto] de [categoría origen] a [categoría destino]`")
        msg.append("Ej: `Mover 2000 de Transporte a Supermercado`")

        await update.message.reply_text("\n".join(msg), parse_mode="Markdown")
        context.user_data["redist_mode"] = True

    async def handle_move(self, update: Update, text: str, app=None):
        """Parse 'Mover X de Y a Z' and update sheets."""
        match = re.match(r"mover\s+([\d.,]+)\s+de\s+(.+?)\s+a\s+(.+)", text.lower())
        if not match:
            await update.message.reply_text(
                "No entendí. Usa: `Mover [monto] de [origen] a [destino]`",
                parse_mode="Markdown",
            )
            return

        amount_str = match.group(1).replace(",", "")
        try:
            amount = float(amount_str)
        except ValueError:
            await update.message.reply_text("Monto inválido.")
            return

        from_cat = match.group(2).strip()
        to_cat = match.group(3).strip()

        try:
            self.sheets.move_budget_funds(from_cat, to_cat, amount)
            confirm = f"✅ Movidos RD$ {amount:,.0f} de {from_cat} a {to_cat}"
            await update.message.reply_text(confirm, parse_mode="Markdown")
            # Notify the other user
            if app:
                other_id = next((uid for uid in ALLOWED_USER_IDS if uid != update.message.from_user.id), None)
                if other_id:
                    await app.bot.send_message(chat_id=other_id, text=confirm, parse_mode="Markdown")
        except ValueError as e:
            await update.message.reply_text(f"⚠️ {e}")
        except Exception as e:
            await update.message.reply_text(f"⚠️ Error actualizando Sheets: {e}")