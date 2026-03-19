"""Spend entry handler — natural language + /gasto command."""
import logging
from datetime import datetime
from typing import Optional

from telegram import Update
from telegram.ext import ContextTypes

from bot.models import Spend
from bot.services.parser import SpendParser, ParseResult
from bot.services.sheets import SheetsService

logger = logging.getLogger(__name__)

# Persistent storage for user names
_user_names: dict[int, str] = {}


class SpendHandler:
    def __init__(self, parser: SpendParser, sheets_service: SheetsService):
        self.parser = parser
        self.sheets = sheets_service

    async def handle(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.message.from_user.id
        text = update.message.text.strip()

        # Greet new users or handle /start
        if text in ("/start", "/ayuda", "/help"):
            await self._send_help(update)
            return

        # Remember user name
        first_name = update.message.from_user.first_name or ""
        last_name = update.message.from_user.last_name or ""
        full_name = f"{first_name} {last_name}".strip()
        if full_name:
            _user_names[user_id] = full_name

        # Parse spend
        result = self.parser.parse(text)

        if not result.success:
            if result.amount > 0:
                await update.message.reply_text(
                    f" No reconocí la categoría. ¿En qué categoría fue?\n\n"
                    f"(Escribiste: '{text}')"
                )
                # Store partial result for next message
                context.user_data["pending_spend"] = result
            else:
                await update.message.reply_text(
                    " No pude leer el monto. Prueba: 'Gasté 1500 en super'"
                )
            return

        # Handle pending spend with category
        pending = context.user_data.get("pending_spend")
        if pending and isinstance(pending, ParseResult):
            context.user_data.pop("pending_spend", None)
            result.category = pending.category or result.category
            result.note = pending.note or result.note

        person = _user_names.get(user_id, f"Usuario {user_id}")
        spend = Spend(
            amount=result.amount,
            category=result.category,
            person=person,
            note=result.note,
            message=result.raw_text,
            timestamp=datetime.now(),
        )

        try:
            self.sheets.append_spend(spend)
            await update.message.reply_text(
                f"✅ Registrado: RD$ {spend.amount:,.0f} en {spend.category}\n"
                f"   Nota: {spend.note}" if spend.note else ""
            )
        except Exception as e:
            logger.error(f"Failed to save spend: {e}")
            await update.message.reply_text(
                "⚠️ Hubo un error guardando el gasto. Se guardará localmente."
            )
            # Queue to SQLite fallback
            from bot.services.local_queue import LocalQueue
            queue = LocalQueue()
            queue.enqueue(spend)
            logger.warning(f"Spend queued locally: {spend}")

    async def _send_help(self, update: Update):
        await update.message.reply_text(
            "💰 *Bot de Gastos — Comandos*\n\n"
            "• `Gasté 1500 en super` — registrar gasto\n"
            "• `/gasto 1500 super` — comando directo\n"
            "• `Resumen` — estado del mes\n"
            "• `Presupuesto` — ver presupuestos\n"
            "• ` gasté 300 de almuerzo` — otra forma\n"
            "• ` ayuda` — este mensaje\n",
            parse_mode="Markdown",
        )