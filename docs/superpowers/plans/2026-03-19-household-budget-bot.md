# Household Budget Bot — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Telegram bot running on a Raspberry Pi that lets Santana and Nathaly log daily expenses in natural language, tracks spending against a Google Sheets budget, sends threshold/burn-rate alerts, delivers weekly Monday summaries, and suggests fund redistribution on overspend.

**Architecture:** Single Python process with a python-telegram-bot dispatcher. Google Sheets is the persistence layer (budget source + gastos log). APScheduler handles weekly/daily cron jobs. SQLite queues entries if Sheets is unavailable.

**Tech Stack:** Python 3.10+ | python-telegram-bot | gspread | google-auth | APScheduler | pytest | SQLite (fallback)

---

## File Structure

```
hormigueo/
├── bot/
│   ├── __init__.py
│   ├── main.py              # Entry point, bot dispatcher, scheduler
│   ├── config.py            # Env vars, settings, user whitelist
│   ├── models.py            # Spend, Category, BudgetEntry, Alert data classes
│   ├── services/
│   │   ├── __init__.py
│   │   ├── sheets.py        # Google Sheets read/write (gspread)
│   │   ├── parser.py        # NL spend parser + category matcher
│   │   ├── alerts.py         # Alert engine (threshold, burn rate, prediction)
│   │   └── scheduler.py     # APScheduler wrapper
│   └── handlers/
│       ├── __init__.py
│       ├── spend.py         # /gasto + NL spend handler
│       ├── budget.py        # Presupuesto, gastos query handlers
│       ├── summary.py       # Weekly summary, on-demand resumen
│       ├── alerts.py         # Alert status, threshold override
│       └── redistribution.py # Emergency fund redistribution
├── tests/
│   ├── __init__.py
│   ├── test_parser.py
│   ├── test_alerts.py
│   ├── test_sheets.py
│   └── test_handlers.py
├── requirements.txt
└── README.md
```

---

## Phase 1: Scaffold & Models

### Task 1: Project scaffold

**Files:**
- Create: `requirements.txt`
- Create: `bot/__init__.py`
- Create: `bot/services/__init__.py`
- Create: `bot/handlers/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create requirements.txt**

```txt
python-telegram-bot==20.7
gspread==6.1.0
google-auth==2.29.0
 APScheduler==3.10.4
python-dotenv==1.0.1
pytest==8.1.1
pytest-asyncio==0.23.6
```

- [ ] **Step 2: Create all __init__.py files**

```python
# bot/__init__.py
"""Household Budget Bot."""
```

```python
# bot/services/__init__.py
"""Services layer."""
```

```python
# bot/handlers/__init__.py
"""Telegram handlers."""
```

```python
# tests/__init__.py
"""Tests."""
```

- [ ] **Step 3: Commit**

```bash
git add requirements.txt bot/__init__.py bot/services/__init__.py bot/handlers/__init__.py tests/__init__.py
git commit -m "feat: project scaffold and requirements"
```

---

### Task 2: Config module

**Files:**
- Create: `bot/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_config.py
import os
from dotenv import load_dotenv

def test_config_loads_env_vars(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token_123")
    monkeypatch.setenv("GOOGLE_SHEETS_ID", "sheet_id_456")
    monkeypatch.setenv("ALLOWED_USER_IDS", "111,222")
    # reload config
    import importlib
    import bot.config
    importlib.reload(bot.config)
    assert bot.config.TELEGRAM_BOT_TOKEN == "test_token_123"
    assert bot.config.GOOGLE_SHEETS_ID == "sheet_id_456"
    assert bot.config.ALLOWED_USER_IDS == [111, 222]
```

- [ ] **Step 2: Run test — verify it fails**

```bash
pytest tests/test_config.py -v
```

- [ ] **Step 3: Write minimal config.py**

```python
# bot/config.py
"""Settings from environment variables."""
import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
GOOGLE_SHEETS_ID = os.getenv("GOOGLE_SHEETS_ID", "")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
ALLOWED_USER_IDS = [int(u) for u in os.getenv("ALLOWED_USER_IDS", "").split(",") if u]
ADMIN_USER_ID = int(os.getenv("ADMIN_USER_ID", "0"))
TIMEZONE = os.getenv("TIMEZONE", "America/Santo_Domingo")  # AST = UTC-4
LOCALE = os.getenv("LOCALE", "es_DO")  # Spanish, Dominican
DEFAULT_ALERT_THRESHOLDS = [0.70, 0.90, 1.00]  # 70%, 90%, 100%
SCHEDULER_MORNING_HOUR = 8   # Monday summary
SCHEDULER_NIGHT_HOUR = 20    # Daily burn rate check
```

- [ ] **Step 4: Run test — verify it passes**

```bash
pytest tests/test_config.py -v
```

- [ ] **Step 5: Commit**

```bash
git add bot/config.py tests/test_config.py
git commit -m "feat: add config module with env vars"
```

---

### Task 3: Data models

**Files:**
- Create: `bot/models.py`
- Test: `tests/test_models.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_models.py
from datetime import datetime
from bot.models import Spend, Category, Budget, Alert

def test_spend_creation():
    s = Spend(
        amount=1500,
        category="Supermercado",
        person="Santana",
        note="mercado amigo",
        message="Gasté 1500 en supermercado - mercado amigo",
        timestamp=datetime(2026, 3, 19, 10, 30)
    )
    assert s.amount == 1500
    assert s.category == "Supermercado"
    assert s.person == "Santana"

def test_category_aliases():
    from bot.models import Category
    c = Category(name="Supermercado", aliases=["super", "alimentos", "comida"])
    assert c.matches("super") == True
    assert c.matches("comida") == True
    assert c.matches("unknown") == False

def test_budget_spent_ratio():
    b = Budget(category="Gasolina", monthly_limit=5000, spent=3500)
    assert b.spent_ratio == 0.70
    assert b.is_over_budget() == False

    b2 = Budget(category="Gasolina", monthly_limit=5000, spent=5500)
    assert b2.is_over_budget() == True
```

- [ ] **Step 2: Run test — verify it fails**

```bash
pytest tests/test_models.py -v
```

- [ ] **Step 3: Write minimal models.py**

```python
# bot/models.py
"""Core data classes."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Spend:
    amount: float
    category: str
    person: str
    note: str = ""
    message: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    id: Optional[str] = None  # for local queue tracking


@dataclass
class Category:
    name: str
    aliases: list[str] = field(default_factory=list)
    alert_thresholds: list[float] = field(default_factory=lambda: [0.70, 0.90, 1.00])
    is_active: bool = True

    def matches(self, text: str) -> bool:
        text = text.lower().strip()
        if self.name.lower() == text:
            return True
        return any(alias.lower() == text for alias in self.aliases)


@dataclass
class Budget:
    category: str
    monthly_limit: float
    spent: float = 0.0
    alert_threshold: float = 0.70
    alerted_thresholds: set[float] = field(default_factory=set)

    @property
    def spent_ratio(self) -> float:
        if self.monthly_limit == 0:
            return 0.0
        return self.spent / self.monthly_limit

    def is_over_budget(self) -> bool:
        return self.spent > self.monthly_limit

    def should_alert(self, threshold: float) -> bool:
        return (
            threshold not in self.alerted_thresholds
            and self.spent_ratio >= threshold
        )

    def mark_alerted(self, threshold: float):
        self.alerted_thresholds.add(threshold)

    def reset_alerts(self):
        self.alerted_thresholds = set()


@dataclass
class Alert:
    kind: str  # "threshold" | "burn_rate" | "overspend_prediction"
    category: str
    threshold: float
    message: str
    created_at: datetime = field(default_factory=datetime.now)
```

- [ ] **Step 4: Run test — verify it passes**

```bash
pytest tests/test_models.py -v
```

- [ ] **Step 5: Commit**

```bash
git add bot/models.py tests/test_models.py
git commit -m "feat: add data models (Spend, Category, Budget, Alert)"
```

---

## Phase 2: Natural Language Parser

### Task 4: NL spend parser

**Files:**
- Create: `bot/services/parser.py`
- Test: `tests/test_parser.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_parser.py
import pytest
from bot.services.parser import SpendParser, ParseResult

@pytest.fixture
def parser():
    from bot.models import Category
    categories = [
        Category(name="Supermercado", aliases=["super", "alimentos", "comida"]),
        Category(name="Gasolina", aliases=["gas"]),
        Category(name="Restaurantes", aliases=["rest", "almuerzo", "comida"]),
        Category(name="Ropa", aliases=[]),
        Category(name="Transporte", aliases=["trans"]),
        Category(name="Alquiler", aliases=[]),
        Category(name="Salud", aliases=["doctor", "medicina"]),
        Category(name="Entretenimiento", aliases=["cines", "netflix", "pelis"]),
    ]
    return SpendParser(categories)

def test_parse_gaste_en(parser):
    result = parser.parse("Gasté 1500 en supermercado")
    assert result.success == True
    assert result.amount == 1500
    assert result.category == "Supermercado"
    assert result.note == ""

def test_parse_compre_de(parser):
    result = parser.parse("Compré 300 de almuerzo")
    assert result.success == True
    assert result.amount == 300
    assert result.category == "Restaurantes"

def test_parse_bare_amount_with_alias(parser):
    result = parser.parse("5100 gasolina")
    assert result.success == True
    assert result.amount == 5100
    assert result.category == "Gasolina"

def test_parse_with_note(parser):
    result = parser.parse("Gasté 500 en super - mercado amigo")
    assert result.success == True
    assert result.amount == 500
    assert result.category == "Supermercado"
    assert result.note == "mercado amigo"

def test_parse_pague_en(parser):
    result = parser.parse("Pagué 2000 en ropa para el niño")
    assert result.success == True
    assert result.category == "Ropa"
    assert result.amount == 2000

def test_parse_gastamos(parser):
    result = parser.parse("Gastamos 3500 en super")
    assert result.success == True
    assert result.amount == 3500

def test_parse_unknown_category_returns_partial(parser):
    result = parser.parse("Gasté 100 en algo desconocido")
    assert result.success == False
    assert result.amount == 100
    assert result.category == ""  # unknown

def test_parse_invalid_amount(parser):
    result = parser.parse("Gasté abc en super")
    assert result.success == False

def test_parse_negative_amount(parser):
    result = parser.parse("Gasté -500 en super")
    assert result.success == False
```

- [ ] **Step 2: Run test — verify it fails**

```bash
pytest tests/test_parser.py -v
```

- [ ] **Step 3: Write minimal parser.py**

```python
# bot/services/parser.py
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
        # Match numbers with optional commas/periods as separators
        # Dominican Pesos: use comma as decimal separator or period
        # Pattern: find the first significant number
        text_for_amount = text.split(" - ")[0]  # exclude notes
        matches = re.findall(r"(\d{1,3}(?:[.,]\d{3})*|\d+)", text_for_amount)
        if not matches:
            return None
        # Take the last match (usually the amount is near the verb)
        num_str = matches[-1].replace(",", "").replace(".", "")
        try:
            return float(num_str)
        except ValueError:
            return None

    def _extract_note(self, text: str) -> str:
        for sep in [" - ", " — "]:
            if sep in text:
                return text.split(sep, 1)[1].strip()
        return ""

    def _match_category(self, text: str) -> str:
        text = text.lower()
        # Try exact match on aliases first
        for cat in self.categories:
            for alias in cat.aliases:
                if alias.lower() in text:
                    return cat.name
        # Try full category name
        for cat in self.categories:
            if cat.name.lower() in text:
                return cat.name
        return ""
```

- [ ] **Step 4: Run test — verify it passes**

```bash
pytest tests/test_parser.py -v
```

- [ ] **Step 5: Commit**

```bash
git add bot/services/parser.py tests/test_parser.py
git commit -m "feat: add natural language spend parser"
```

---

## Phase 3: Google Sheets Service

### Task 5: Sheets service

**Files:**
- Create: `bot/services/sheets.py`
- Test: `tests/test_sheets.py` (mocked)

- [ ] **Step 1: Write failing test**

```python
# tests/test_sheets.py
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime
from bot.services.sheets import SheetsService
from bot.models import Spend, Budget

@pytest.fixture
def mock_gspread():
    with patch("bot.services.sheets.gspread") as mock:
        mock_client = MagicMock()
        mock.authorize.return_value = mock_client
        yield mock, mock_client

def test_load_budgets_creates_budget_objects(mock_gspread):
    mock_gspread, mock_client = mock_gspread
    mock_sheet = MagicMock()
    mock_client.open_by_key.return_value.worksheet.return_value = mock_sheet
    mock_sheet.get_all_records.return_value = [
        {"Categoría": "Supermercado", "Budget Mensual": "5000", "Umbral Alerta (%)": "70", "Activo": "1"},
        {"Categoría": "Gasolina", "Budget Mensual": "3000", "Umbral Alerta (%)": "80", "Activo": "1"},
        {"Categoría": "Alquiler", "Budget Mensual": "33000", "Umbral Alerta (%)": "70", "Activo": "1"},
    ]

    service = SheetsService(sheets_id="fake_id")
    budgets = service.load_budgets()

    assert len(budgets) == 3
    assert budgets[0].category == "Supermercado"
    assert budgets[0].monthly_limit == 5000.0
    assert budgets[1].alert_threshold == 0.80

def test_append_spend_calls_sheets(mock_gspread):
    mock_gspread, mock_client = mock_gspread
    mock_sheet = MagicMock()
    mock_client.open_by_key.return_value.worksheet.return_value = mock_sheet

    service = SheetsService(sheets_id="fake_id")
    spend = Spend(amount=1500, category="Supermercado", person="Santana", note="test", timestamp=datetime(2026, 3, 19))
    service.append_spend(spend)

    mock_sheet.append_row.assert_called_once()
    row = mock_sheet.append_row.call_args[0][0]
    assert row[2] == "Supermercado"
    assert row[3] == 1500
    assert row[1] == "Santana"
```

- [ ] **Step 2: Run test — verify it fails**

```bash
pytest tests/test_sheets.py -v
```

- [ ] **Step 3: Write minimal sheets.py**

```python
# bot/services/sheets.py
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
        """Update the alert threshold for a category in the sheet. threshold_pct is 0.0–1.0."""
        ws = self.get_worksheet(self.BUDGET_SHEET)
        records = ws.get_all_records()
        for i, row in enumerate(records):
            if str(row.get("Categoría", "")).strip() == category:
                row_num = i + 2  # 1-indexed + header
                ws.update_cell(row_num, 3, int(threshold_pct * 100))
                self._cache_timestamp = None
                return
        raise ValueError(f"Categoría no encontrada: {category}")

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
                    if person is None or str(row.get("Persona", "")) == person:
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
```

- [ ] **Step 4: Run test — verify it passes**

```bash
pytest tests/test_sheets.py -v
```

- [ ] **Step 5: Commit**

```bash
git add bot/services/sheets.py tests/test_sheets.py
git commit -m "feat: add Google Sheets service with budget loading and spend appending"
```

---

### Task 5b: Local queue (SQLite fallback)

**Files:**
- Create: `bot/services/local_queue.py`
- Test: `tests/test_local_queue.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_local_queue.py
import pytest
import tempfile
import os
from datetime import datetime
from bot.services.local_queue import LocalQueue
from bot.models import Spend

def test_enqueue_and_fetch():
    with tempfile.TemporaryDirectory() as tmpdir:
        db = os.path.join(tmpdir, "queue.db")
        q = LocalQueue(db_path=db)
        spend = Spend(amount=500, category="Test", person="Santana", timestamp=datetime.now())
        q.enqueue(spend)
        pending = q.fetch_pending()
        assert len(pending) == 1
        assert pending[0].amount == 500
        q.mark_done(pending[0].id)
        assert len(q.fetch_pending()) == 0
```

- [ ] **Step 2: Run test — verify it fails**

```bash
pytest tests/test_local_queue.py -v
```

- [ ] **Step 3: Write local_queue.py**

```python
# bot/services/local_queue.py
"""SQLite queue for spends when Google Sheets is unavailable."""
import sqlite3
import uuid
import json
from datetime import datetime
from dataclasses import asdict
from bot.models import Spend


class LocalQueue:
    def __init__(self, db_path: str = "spend_queue.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS pending_spends (
                    id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    done INTEGER DEFAULT 0
                )
            """)

    def enqueue(self, spend: Spend):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO pending_spends (id, data, created_at) VALUES (?, ?, ?)",
                (str(uuid.uuid4()), json.dumps(asdict(spend)), datetime.now().isoformat()),
            )

    def fetch_pending(self):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT id, data FROM pending_spends WHERE done = 0 ORDER BY created_at"
            ).fetchall()
        result = []
        for row_id, data in rows:
            s = Spend(**json.loads(data))
            s.id = row_id
            result.append(s)
        return result

    def mark_done(self, spend_id: str):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE pending_spends SET done = 1 WHERE id = ?", (spend_id,))
```

- [ ] **Step 4: Run test — verify it passes**

```bash
pytest tests/test_local_queue.py -v
```

- [ ] **Step 5: Commit**

```bash
git add bot/services/local_queue.py tests/test_local_queue.py
git commit -m "feat: add SQLite local queue for Sheets failover"
```

---

## Phase 4: Alert Engine

### Task 6: Alert engine

**Files:**
- Create: `bot/services/alerts.py`
- Test: `tests/test_alerts.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_alerts.py
import pytest
from datetime import datetime
from bot.services.alerts import AlertEngine
from bot.models import Budget, Alert

@pytest.fixture
def engine():
    return AlertEngine()

def test_threshold_alert_fires_at_70_percent(engine):
    budget = Budget(category="Supermercado", monthly_limit=1000, spent=700)
    alerts = engine.check_threshold_alerts([budget])
    assert len(alerts) == 1
    assert alerts[0].kind == "threshold"
    assert alerts[0].threshold == 0.70
    assert "70%" in alerts[0].message

def test_threshold_alert_does_not_fire_twice_same_threshold(engine):
    budget = Budget(category="Supermercado", monthly_limit=1000, spent=700)
    budget.mark_alerted(0.70)
    alerts = engine.check_threshold_alerts([budget])
    assert len(alerts) == 0

def test_burn_rate_alert(engine):
    # Simulate day 19 of a 31-day month with 93% spent
    budget = Budget(category="Gasolina", monthly_limit=3000, spent=2790)
    alerts = engine.check_burn_rate(budget, day_of_month=19, days_in_month=31)
    assert len(alerts) == 1
    assert alerts[0].kind == "burn_rate"
    assert "93%" in alerts[0].message

def test_overspend_prediction(engine):
    budget = Budget(category="Restaurantes", monthly_limit=2000, spent=1800)
    # Day 15, pace is very high
    alerts = engine.predict_overspend(budget, day_of_month=15, days_in_month=31)
    assert len(alerts) == 1
    assert alerts[0].kind == "overspend_prediction"
    assert "RD$" in alerts[0].message

def test_no_alert_when_under_budget(engine):
    budget = Budget(category="Transporte", monthly_limit=5000, spent=1000)
    threshold_alerts = engine.check_threshold_alerts([budget])
    burn_alerts = engine.check_burn_rate(budget, day_of_month=19, days_in_month=31)
    assert len(threshold_alerts) == 0
    assert len(burn_alerts) == 0
```

- [ ] **Step 2: Run test — verify it fails**

```bash
pytest tests/test_alerts.py -v
```

- [ ] **Step 3: Write minimal alerts.py**

```python
# bot/services/alerts.py
"""Alert engine: threshold, burn rate, overspend prediction."""
from datetime import datetime
from bot.models import Budget, Alert


class AlertEngine:
    def check_threshold_alerts(self, budgets: list[Budget]) -> list[Alert]:
        """Check if any budget crossed a new threshold."""
        alerts = []
        for budget in budgets:
            for threshold in budget.alert_thresholds:
                if budget.should_alert(threshold):
                    budget.mark_alerted(threshold)
                    pct = int(threshold * 100)
                    alerts.append(Alert(
                        kind="threshold",
                        category=budget.category,
                        threshold=threshold,
                        message=(
                            f"⚠️ Alerta: {budget.category} lleva {pct}% del presupuesto "
                            f"({budget.spent:,.0f}/{budget.monthly_limit:,.0f} RD$)"
                        ),
                    ))
        return alerts

    def check_burn_rate(self, budget: Budget, day_of_month: int, days_in_month: int) -> list[Alert]:
        """Check if current spending pace will exceed budget by month end."""
        if day_of_month == 0 or budget.monthly_limit == 0:
            return []
        daily_avg = budget.spent / day_of_month
        projected_total = daily_avg * days_in_month
        if projected_total > budget.monthly_limit:
            overspend = projected_total - budget.monthly_limit
            pct = int((projected_total / budget.monthly_limit) * 100)
            return [Alert(
                kind="burn_rate",
                category=budget.category,
                threshold=0.0,
                message=(
                    f"🔥 Ritmo de gasto: {budget.category} va para {pct}% del presupuesto "
                    f"este mes (RD$ {overspend:,.0f} de exceso proyectado)"
                ),
            )]
        return []

    def predict_overspend(self, budget: Budget, day_of_month: int, days_in_month: int) -> list[Alert]:
        """Predict the specific date when budget will be exceeded."""
        if day_of_month == 0 or budget.spent == 0 or budget.monthly_limit == 0:
            return []
        daily_rate = budget.spent / day_of_month
        if daily_rate == 0:
            return []
        days_until_exhausted = budget.monthly_limit / daily_rate
        if days_until_exhausted <= days_in_month:
            projected_date = datetime.now().replace(
                day=min(int(days_until_exhausted), days_in_month)
            )
            overspend = (daily_rate * days_in_month) - budget.monthly_limit
            return [Alert(
                kind="overspend_prediction",
                category=budget.category,
                threshold=1.0,
                message=(
                    f"📅 Proyección: {budget.category} excederá el presupuesto en "
                    f"~{projected_date.strftime('%d %b')} "
                    f"(RD$ {overspend:,.0f} de exceso si sigues así)"
                ),
            )]
        return []
```

- [ ] **Step 4: Run test — verify it passes**

```bash
pytest tests/test_alerts.py -v
```

- [ ] **Step 5: Commit**

```bash
git add bot/services/alerts.py tests/test_alerts.py
git commit -m "feat: add alert engine (threshold, burn rate, overspend prediction)"
```

---

## Phase 5: Telegram Handlers

### Task 7: Spend handler

**Files:**
- Create: `bot/handlers/spend.py`
- Test: `tests/test_handlers.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_handlers.py
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from bot.handlers.spend import SpendHandler

@pytest.fixture
def mock_parser():
    p = MagicMock()
    from bot.services.parser import ParseResult
    p.parse.return_value = ParseResult(success=True, amount=1500, category="Supermercado", note="test")
    return p

@pytest.fixture
def mock_sheets():
    s = MagicMock()
    s.append_spend.return_value = True
    s.load_budgets.return_value = []
    return s

@pytest.mark.asyncio
async def test_spend_handler_success(mock_parser, mock_sheets):
    handler = SpendHandler(parser=mock_parser, sheets_service=mock_sheets)
    update = MagicMock()
    update.message.from_user.id = 111
    update.message.text = "Gasté 1500 en super"
    update.message.reply_text = AsyncMock()

    await handler.handle(update)

    update.message.reply_text.assert_called_once()
    call_args = update.message.reply_text.call_args[0][0]
    assert "1500" in call_args
    assert "Supermercado" in call_args
    mock_sheets.append_spend.assert_called_once()
```

- [ ] **Step 2: Run test — verify it fails**

```bash
pytest tests/test_handlers.py -v
```

- [ ] **Step 3: Write spend.py handler**

```python
# bot/handlers/spend.py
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
        if context.user_data.get("pending_spend"):
            pending = context.user_data.pop("pending_spend")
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
```

- [ ] **Step 4: Run test — verify it passes**

```bash
pytest tests/test_handlers.py -v
```

- [ ] **Step 5: Commit**

```bash
git add bot/handlers/spend.py tests/test_handlers.py
git commit -m "feat: add spend handler with natural language parsing"
```

---

### Task 8: Budget & summary handlers

**Files:**
- Create: `bot/handlers/budget.py`
- Create: `bot/handlers/summary.py`
- Test: add to `tests/test_handlers.py`

- [ ] **Step 1: Write budget handler**

```python
# bot/handlers/budget.py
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
```

- [ ] **Step 2: Write summary handler**

```python
# bot/handlers/summary.py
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
```

- [ ] **Step 3: Commit**

```bash
git add bot/handlers/budget.py bot/handlers/summary.py
git commit -m "feat: add budget and summary handlers"
```

---

### Task 9: Alerts & redistribution handlers

**Files:**
- Create: `bot/handlers/alerts.py`
- Create: `bot/handlers/redistribution.py`
- Modify: `bot/services/sheets.py` — add `update_budget_limit()` method

- [ ] **Step 1: Write alerts.py**

```python
# bot/handlers/alerts.py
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

        matched[0].alert_thresholds = [pct]  # pct is already 0.0–1.0 from input / 100
        # Persist to sheets
        self.sheets.update_budget_threshold(matched[0].category, pct)
        await update.message.reply_text(
            f"✅ Umbral de alerta para *{matched[0].category}* "
            f"actualizado a {int(pct * 100)}%",
            parse_mode="Markdown",
        )
```

- [ ] **Step 2: Write redistribution.py**

```python
# bot/handlers/redistribution.py
"""Emergency fund redistribution handler."""
import re
from telegram import Update
from telegram.ext import ContextTypes

from bot.config import ALLOWED_USER_IDS

from bot.services.sheets import SheetsService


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
        context.user_data["redist_mode"] = True  # next message is a move command

    async def handle_move(self, update: Update, text: str, app=None):
        """Parse 'Mover X de Y a Z' and update sheets."""
        # Parse pattern: Mover 2000 de Transporte a Supermercado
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

        # Update sheets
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
```

- [ ] **Step 3: Commit**

```bash
git add bot/handlers/alerts.py bot/handlers/redistribution.py
git commit -m "feat: add alerts and redistribution handlers"
```

---

## Phase 6: Main Bot & Scheduler

### Task 10: Scheduler service

**Files:**
- Create: `bot/services/scheduler.py`
- Test: `tests/test_scheduler.py`

- [ ] **Step 1: Write scheduler.py**

```python
# bot/services/scheduler.py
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
                CronTrigger(day_of_week="mon", hour=8, minute=0, tz="America/Santo_Domingo"),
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
            CronTrigger(hour=20, minute=0, tz="America/Santo_Domingo"),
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
```

- [ ] **Step 2: Write failing test**

```python
# tests/test_scheduler.py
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
```

- [ ] **Step 3: Run test — verify it passes**

```bash
pytest tests/test_scheduler.py -v
```

- [ ] **Step 4: Commit**

```bash
git add bot/services/scheduler.py tests/test_scheduler.py
git commit -m "feat: add scheduler service with APScheduler"
```

---

### Task 11: Main bot entry point

**Files:**
- Create: `bot/main.py`

- [ ] **Step 1: Write main.py**

```python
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
            all_alerts.extend(burn_alerts)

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
        # Weekly summary scheduled once we have chat IDs from first interaction
        self.scheduler.start()

        logger.info("Bot starting...")
        app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    BudgetBot().run()
```

- [ ] **Step 2: Commit**

```bash
git add bot/main.py
git commit -m "feat: add main bot entry point with dispatcher and scheduler"
```

---

## Phase 7: README

### Task 12: README

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README.md**

```markdown
# Household Budget Bot

Telegram bot for Santana & Nathaly to track daily spending against a Google Sheets budget.

## Setup

### 1. Clone & install

```bash
pip install -r requirements.txt
```

### 2. Google Sheets

- Create a Google Sheet and share it with the service account email.
- Sheet must have these tabs:
  - **Presupuesto 2026** — columns: Categoría, Budget Mensual, Umbral Alerta (%), Activo
  - **Gastos** — columns: Timestamp, Persona, Categoría, Monto, Nota, Mensaje Original

### 3. Environment variables

Create a `.env` file:

```env
TELEGRAM_BOT_TOKEN=your_token_from_botfather
GOOGLE_SHEETS_ID=your_sheet_id
GOOGLE_CREDENTIALS_FILE=credentials.json
ALLOWED_USER_IDS=111111,222222
ADMIN_USER_ID=111111
TIMEZONE=America/Santo_Domingo
```

### 4. Telegram bot

Start the bot:

```bash
python -m bot.main
```

The bot runs 24/7 on a Raspberry Pi. Use `systemd` or `supervisord` to keep it running.
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README"
```

---

## Task summary

| # | Task | Status |
|---|------|--------|
| 1 | Project scaffold | ☐ |
| 2 | Config module | ☐ |
| 3 | Data models | ☐ |
| 4 | NL spend parser | ☐ |
| 5 | Google Sheets service | ☐ |
| 5b | Local queue (SQLite fallback) | ☐ |
| 6 | Alert engine | ☐ |
| 7 | Spend handler | ☐ |
| 8 | Budget & summary handlers | ☐ |
| 9 | Alerts & redistribution handlers | ☐ |
| 10 | Scheduler service | ☐ |
| 11 | Main bot entry point | ☐ |
| 12 | README | ☐ |
