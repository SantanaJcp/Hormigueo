"""Google Sheets integration via gspread."""
import logging
from datetime import datetime
from typing import Optional

import gspread
from google.auth import load_credentials_from_file

from bot.models import Spend, Budget

logger = logging.getLogger(__name__)


class SheetsService:
    BUDGET_SHEET = "Presupuesto 2026"
    GASTOS_SHEET = "Gastos"

    def __init__(self, sheets_id: str, credentials_file: str = "credentials.json"):
        self.sheets_id = sheets_id
        self.credentials_file = credentials_file
        self._client = None
        self._budget_cache: list[Budget] = []
        self._cache_timestamp: Optional[datetime] = None

    @property
    def client(self):
        if self._client is None:
            creds, _ = load_credentials_from_file(self.credentials_file)
            self._client = gspread.authorize(creds)
        return self._client

    def get_worksheet(self, name: str):
        return self.client.open_by_key(self.sheets_id).worksheet(name)

    def load_budgets(self, force_refresh: bool = False) -> list[Budget]:
        """Load budgets from Presupuesto 2026 sheet."""
        now = datetime.now()
        if (
            not force_refresh
            and self._budget_cache
            and self._cache_timestamp
            and (now - self._cache_timestamp).seconds < 300  # 5-min cache
        ):
            return self._budget_cache

        try:
            ws = self.get_worksheet(self.BUDGET_SHEET)
            records = ws.get_all_records()
            budgets = []
            for row in records:
                if str(row.get("Activo", "1")).strip() in ("0", "false", "False"):
                    continue
                category = str(row.get("Categoría", "")).strip()
                limit = self._parse_amount(row.get("Budget Mensual", "0"))
                threshold = self._parse_threshold(row.get("Umbral Alerta (%)", "70"))
                if category:
                    budgets.append(Budget(
                        category=category,
                        monthly_limit=limit,
                        alert_threshold=threshold,
                        alert_thresholds=[threshold],
                    ))
            self._budget_cache = budgets
            self._cache_timestamp = now
            return budgets
        except Exception as e:
            logger.error(f"Failed to load budgets: {e}")
            return self._budget_cache or []

    def _parse_amount(self, value) -> float:
        if isinstance(value, (int, float)):
            return float(value)
        return float(str(value).replace(",", "").replace(" ", ""))

    def _parse_threshold(self, value) -> float:
        try:
            return float(str(value).replace("%", "").strip()) / 100
        except:
            return 0.70

    def append_spend(self, spend: Spend) -> bool:
        """Append a spend entry to the Gastos sheet."""
        try:
            ws = self.get_worksheet(self.GASTOS_SHEET)
            row = [
                spend.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                spend.person,
                spend.category,
                spend.amount,
                spend.note,
                spend.message,
            ]
            ws.append_row(row)
            # Invalidate budget cache since spending changed
            self._cache_timestamp = None
            return True
        except Exception as e:
            logger.error(f"Failed to append spend: {e}")
            raise

    def get_spends_this_month(self, person: Optional[str] = None) -> list[Spend]:
        """Get all spends from the current month."""
        try:
            ws = self.get_worksheet(self.GASTOS_SHEET)
            records = ws.get_all_records()
            now = datetime.now()
            spends = []
            for row in records:
                ts = row.get("Timestamp", "")
                if not ts:
                    continue
                try:
                    dt = datetime.strptime(str(ts), "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue
                if dt.year == now.year and dt.month == now.month:
                    if person is None or person in str(row.get("Persona", "")):
                        spends.append(Spend(
                            amount=float(row.get("Monto", 0)),
                            category=str(row.get("Categoría", "")),
                            person=str(row.get("Persona", "")),
                            note=str(row.get("Nota", "")),
                            message=str(row.get("Mensaje Original", "")),
                            timestamp=dt,
                        ))
            return spends
        except Exception as e:
            logger.error(f"Failed to load spends: {e}")
            return []

    def move_budget_funds(self, from_category: str, to_category: str, amount: float):
        """Decrease budget limit of from_category and increase to_category by amount."""
        ws = self.get_worksheet(self.BUDGET_SHEET)
        records = ws.get_all_records()
        rows = ws.get_all_values()

        from_row = None
        to_row = None
        for i, row in enumerate(records):
            if str(row.get("Categoría", "")).strip() == from_category:
                from_row = i + 2  # +2: 1-indexed + header row
            if str(row.get("Categoría", "")).strip() == to_category:
                to_row = i + 2

        if from_row is None or to_row is None:
            raise ValueError(f"Categoría no encontrada: {from_category} o {to_category}")

        # Column B is "Budget Mensual"
        current_from = self._parse_amount(ws.cell(from_row, 2).value)
        current_to = self._parse_amount(ws.cell(to_row, 2).value)

        if current_from - amount < 0:
            raise ValueError(f"No hay suficiente presupuesto en {from_category}")

        ws.update_cell(from_row, 2, current_from - amount)
        ws.update_cell(to_row, 2, current_to + amount)
        # Invalidate cache
        self._cache_timestamp = None

    def update_budget_threshold(self, category: str, threshold_pct: float):
        """Update the alert threshold for a category in the sheet. threshold_pct is 0.0-1.0."""
        ws = self.get_worksheet(self.BUDGET_SHEET)
        records = ws.get_all_records()
        for i, row in enumerate(records):
            if str(row.get("Categoría", "")).strip() == category:
                row_num = i + 2  # 1-indexed + header
                ws.update_cell(row_num, 3, int(threshold_pct * 100))
                self._cache_timestamp = None
                return
        raise ValueError(f"Categoría no encontrada: {category}")