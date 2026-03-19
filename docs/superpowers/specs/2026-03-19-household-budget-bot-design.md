# Household Budget Bot — Design Spec

## Context

Santana and Nathaly currently track monthly household spending in a WhatsApp group chat, manually registering daily expenses. They have a detailed Excel budget spreadsheet (Presupuesto2026.xlsx) covering income, fixed expenses, savings, debts, and tithes/offerings across multiple categories.

They want a Telegram bot to replace the WhatsApp group chat, providing:
- Natural language spend logging
- Real-time budget tracking and alerts
- Weekly and monthly summaries
- Fund redistribution suggestions on overspend

## Stack

| Layer | Choice |
|-------|--------|
| Bot platform | Telegram Bot API |
| Language | Python 3.10+ |
| Sheets | Google Sheets API (gspread) |
| Server | Raspberry Pi (Raspberry Pi OS / Ubuntu) |
| Hosting | Home server, always-on |

## Budget Categories (from spreadsheet)

### Income
- Claro, Nathaly, Maxime, Teleperformance (salaries + bonuses)

### Fixed Expenses — Vivienda
- Alquiler (rent)
- Gas
- Energía Eléctrica
- Teléfono casa / Internet
- Celulares
- Otros gastos Vivienda

### Variable Expenses
- Alimentos (Supermercado)
- Restaurantes
- Gasolina
- Transporte
- Entretenimiento
- Ropa
- Salud
- Educación
- Otros

### Savings & Mandatory
- Ofrendas
- Fondo de ahorro
- Vacaciones

### Diezmos (auto-calculated)
- Diezmo (10% of income — calculated automatically, not logged manually)

## Spending Entry Format

### Natural Language Parsing

The bot parses messages like:
- "Gasté 1500 en supermercado" → category: Supermercado, amount: RD$1,500
- "Compré 300 de almuerzo" → category: Restaurantes, amount: RD$300
- "5100 gasolina" → category: Gasolina, amount: RD$5,100
- "Pagué 2000 en ropa para el niño" → category: Ropa, amount: RD$2,000

### Supported Verbs / Patterns
- "gasté", "gastamos", "compré", "pagué", "saqué" + amount + "en/for/de" + category
- bare amounts with category ("1500 super", "5100 gasolina")

### Bot Identity
- Who spent: bot asks on first use, remembers per user (via Telegram user ID)
- Notes: optional free text after amount ("gasté 500 en super - mercado amigo")

## Google Sheets Structure

### Sheet: "Presupuesto 2026"
Bot reads category budget amounts from here. Santana maintains this sheet.

**Columns:** Categoría | Budget Mensual | Umbral Alerta (%) | Activo

### Sheet: "Gastos"
Bot appends all spending entries here.

**Columns:** Timestamp | Persona | Categoría | Monto | Nota | Mensaje Original

### Sheet: "Resumen"
Optional dashboard. Bot updates monthly totals per category here.

**Columns:** Categoría | Total Mes | Budget | Diferencia | % Usado

## Alert System

### Threshold Alerts (per category)
- Default: **70%, 90%, 100%** of category budget
- Custom per-category: user can override (e.g., "alerta super 80%")
- Alert fires once per threshold per month (no spam)

### Burn Rate Alert
- Calculated: (spent so far / days elapsed) × days in month
- Fires if projected month-end spend > category budget

### Overspend Prediction
- "If you keep spending at this rate in [category], you'll exceed budget by RD$X on [date]"

### Alert Delivery
- Telegram message to user who triggered the overspend
- Weekly summary mentions flagged categories

## Weekly Summary (Monday ~8:00 AM)

Sent every Monday morning to both Santana and Nathaly.

Content:
1. **Week in review** — total spent this week vs last week
2. **Month-to-date** — spent vs budget, % used
3. **Category spotlight** — top 3 over/under budget categories
4. **Projection** — estimated month-end total if current pace continues
5. **Flagged categories** — any categories on track to overspend
6. **Redistribution suggestions** — if overspend detected, suggest where to pull funds from

## Redistribution (Emergency)

Triggered when user asks or when a category hits 100%.

Flow:
1. Bot scans all categories with headroom (spent < budget)
2. Shows: "You have RD$X available across Y categories"
3. User selects categories to pull from
4. Bot updates "Presupuesto 2026" sheet (decreases available categories, increases overspent one)
5. Confirmation sent to both users

## Bot Commands

| Command | Description |
|---------|-------------|
| `/gasto [monto] [categoría] [nota]` | Log a spend (also via natural language) |
| `Resumen` | Current month status |
| `Presupuesto` | Show all category budgets |
| ` gasté [monto] en [categoría]` | Natural language spend |
| ` gasté [monto] de [categoría]` | Natural language spend |
| `Qué he gastado en [categoría]?` | Query spending by category |
| `Alerta` | Current alert status across categories |
| `Alerta [categoría] [porcentaje]` | Set custom alert threshold |
| ` redistribuir` | Trigger emergency fund redistribution |
| ` ayuda` | Show command list |
| ` semanal` | Request weekly summary on demand |

## Configuration

### Bot Owner
- Santana is the admin — can set thresholds, trigger redistribution, request summaries

### Users
- Santana (Telegram ID: to be configured)
- Nathaly (Telegram ID: to be configured)

### Schedule
- Weekly summary: Every Monday at 08:00 AM (local Dominican time, AST = UTC-4)
- Burn rate check: Daily at 20:00

## Error Handling

- **Unknown category**: Bot asks user to confirm or provide category name. New category is logged as-is and flagged for Santana to categorize later.
- **Google Sheets unavailable**: Bot retries 3x with exponential backoff, then notifies user and queues the entry locally (SQLite fallback)
- **Parse failure**: Bot asks user to rephrase the spend message
- **Negative or zero amount**: Rejected with helpful message

## Security

- Bot token stored in environment variable, not in code
- Google Sheets credentials stored in config file with restricted permissions
- Telegram user ID whitelisting (only Santana + Nathaly can interact)

## Project Structure

```
hormigueo/
├── bot/
│   ├── __init__.py
│   ├── main.py              # Entry point
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── spend.py         # Natural language spend parsing
│   │   ├── summary.py       # Weekly/daily summaries
│   │   ├── alerts.py        # Alert logic
│   │   └── budget.py        # Budget queries
│   ├── services/
│   │   ├── __init__.py
│   │   ├── sheets.py         # Google Sheets integration
│   │   ├── parser.py         # NL spend parser
│   │   ├── alerts.py         # Alert engine
│   │   └── scheduler.py      # Weekly/daily job scheduling
│   ├── config.py             # Settings and env vars
│   └── models.py             # Data classes
├── tests/
├── docs/
├── requirements.txt
└── README.md
```

## Out of Scope (v1)

- Multi-currency support
- Recurring transaction templates
- Receipt photo parsing
- WhatsApp integration
- Debt/loan tracking (handled separately in spreadsheet)
- Income logging (budget sheet is source of truth for income)
