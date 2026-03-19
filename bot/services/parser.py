"""Natural language spend parser."""
import re
from dataclasses import dataclass, field
from typing import Optional

from bot.models import Category


@dataclass
class ParseResult:
    success: bool
    amount: float = 0.0
    category: str = ""
    note: str = ""
    raw_text: str = ""
    error: str = ""


class SpendParser:
    VERBS = ["gasté", "gastamos", "compré", "pagué", "saqué", "pague"]
    PREPOSITIONS = ["en", "de", "del", "for"]

    def __init__(self, categories: list[Category]):
        self.categories = categories

    def parse(self, text: str) -> ParseResult:
        text = text.strip()
        raw = text

        # Extract amount
        amount = self._extract_amount(text)
        if amount is None or amount <= 0:
            return ParseResult(success=False, raw_text=raw, error="No se pudo leer el monto")

        # Extract note (everything after " - " or " — ")
        note = self._extract_note(text)

        # Remove the amount from text to help category matching
        text_without_amount = re.sub(r"[\d,]+\.?\d*", "", text.split(" - ")[0].split(" — ")[0]).strip()

        # Try to match category
        category_name = self._match_category(text_without_amount)
        if not category_name:
            return ParseResult(
                success=False,
                amount=amount,
                raw_text=raw,
                error="No se reconoció la categoría"
            )

        return ParseResult(
            success=True,
            amount=amount,
            category=category_name,
            note=note,
            raw_text=raw,
        )

    def _extract_amount(self, text: str) -> Optional[float]:
        # Match numbers - handle negative amounts and thousands separators
        # Dominican Pesos: comma as thousands separator, period as decimal
        text_for_amount = text.split(" - ")[0].split(" — ")[0]  # exclude notes

        # Use re.search to find the FIRST number (with sign if present)
        # Order matters: try simpler \d+ first, then thousands-separated pattern
        match = re.search(r"-?\d+|\d{1,3}(?:,\d{3})*(?:\.\d+)?", text_for_amount)
        if not match:
            return None

        num_str = match.group().replace(",", "")
        try:
            value = float(num_str)
            # Reject negative amounts
            if value < 0:
                return None
            return value
        except ValueError:
            return None

    def _extract_note(self, text: str) -> str:
        for sep in [" - ", " — "]:
            if sep in text:
                return text.split(sep, 1)[1].strip()
        return ""

    def _match_category(self, text: str) -> str:
        text_lower = text.lower()
        # Split into words for word-boundary matching
        words = set(text_lower.split())

        # Try exact word match on aliases first
        for cat in self.categories:
            for alias in cat.aliases:
                if alias.lower() in words:
                    return cat.name
        # Try full category name as word
        for cat in self.categories:
            if cat.name.lower() in words:
                return cat.name
        return ""
