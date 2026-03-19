# Household Budget Bot

Telegram bot for **Santana & Nathaly** to track daily spending against a Google Sheets budget. Runs 24/7 on a Raspberry Pi.

## Features

- **Natural language spend logging** — "Gasté 1500 en super" just works
- **Real-time alerts** — threshold (70/90/100%), burn rate, overspend prediction
- **Weekly Monday summary** — week-over-week comparison, month projection, redistribution suggestions
- **Emergency fund redistribution** — move budget between categories when overspending
- **Google Sheets backend** — your data, your spreadsheet, no lock-in
- **SQLite fallback** — spends queue locally if Sheets is unavailable

---

## Prerequisites

- Raspberry Pi (any model with internet connection)
- Google account (for Sheets)
- Telegram account

---

## Quick Start

### 1. Set Up the Google Sheet

Follow the full guide at `deploy/google-sheets-setup.md`.

In short:
1. Create a Google Sheet named `Presupuesto 2026 — Santana & Nathaly`
2. Add a `Presupuesto 2026` tab with columns: `Categoría | Budget Mensual | Umbral Alerta (%) | Activo`
3. Add a `Gastos` tab with columns: `Timestamp | Persona | Categoría | Monto | Nota | Mensaje Original`
4. Create a Google Cloud project → enable Sheets API → create a Service Account → share the sheet with the service account email

### 2. Set Up Telegram Bot

1. Open Telegram and chat with **@BotFather**
2. Send `/newbot`
3. Follow prompts — give it a name and @username
4. Copy the **bot token** (looks like `123456789:ABCdef...`)
5. Message your bot once to activate it

### 3. Find Your Telegram User ID

1. Open Telegram and chat with **@userinfobot**
2. It replies with your numeric user ID (e.g., `111222333`)
3. Save this — you'll need it for `ALLOWED_USER_IDS` and `ADMIN_USER_ID`

### 4. Deploy to Raspberry Pi

```bash
# On your Pi, clone the repo
git clone https://github.com/YOUR_GIT_REMOTE/hormigueo.git
cd hormigueo

# Run the setup script (installs everything)
bash deploy/setup-pi.sh
```

Or manually:

```bash
# Install system deps
sudo apt update && sudo apt install -y python3-venv libffi-dev libssl-dev

# Create venv and install
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Copy and fill in .env
cp .env.example .env
nano .env   # fill in all values

# Test it works
python -m bot.main
```

### 5. Run with systemd (auto-start on boot)

```bash
# Install the service
sudo cp deploy/hormigueo-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable hormigueo-bot
sudo systemctl start hormigueo-bot

# Check status
sudo systemctl status hormigueo-bot
```

---

## Bot Commands

| Message | What it does |
|---------|-------------|
| `Gasté 1500 en super` | Log a spend |
| `Resumen` | Current month status |
| `Presupuesto` | Show all budgets |
| ` gasté 300 de almuerzo` | Another spend format |
| `Qué he gastado en Supermercado?` | Query by category |
| `Alerta` | Alert status |
| `Alerta Supermercado 80` | Set custom threshold |
| `redistribuir` | Emergency fund reallocation |
| ` semanal` | Get weekly summary on demand |
| `ayuda` | Command list |

---

## Configuration

All configuration is via environment variables in `.env`:

```env
TELEGRAM_BOT_TOKEN=       # From @BotFather
GOOGLE_SHEETS_ID=         # From your Google Sheet URL
GOOGLE_CREDENTIALS_FILE=  # Path to service account JSON (e.g. credentials.json)
ALLOWED_USER_IDS=         # Comma-separated: 111222,333444
ADMIN_USER_ID=             # Your Telegram user ID
TIMEZONE=America/Santo_Domingo
```

---

## Project Structure

```
hormigueo/
├── bot/
│   ├── main.py              # Entry point, dispatcher
│   ├── config.py            # Environment variables
│   ├── models.py            # Spend, Budget, Alert dataclasses
│   ├── handlers/           # Telegram message handlers
│   │   ├── spend.py        # /gasto + NL parsing
│   │   ├── budget.py       # Presupuesto, category queries
│   │   ├── summary.py       # Resumen, weekly summary
│   │   ├── alerts.py       # Alert status, thresholds
│   │   └── redistribution.py
│   └── services/
│       ├── parser.py        # NL spend parser
│       ├── sheets.py        # Google Sheets API
│       ├── alerts.py        # Alert engine
│       ├── scheduler.py      # APScheduler (weekly/daily jobs)
│       └── local_queue.py   # SQLite fallback
├── deploy/
│   ├── setup-pi.sh          # Raspberry Pi setup script
│   ├── hormigueo-bot.service # systemd unit file
│   └── google-sheets-setup.md
├── tests/                   # 28 tests, all passing
├── requirements.txt
└── README.md
```

---

## Updating the Bot

```bash
cd /home/pi/hormigueo
git pull
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart hormigueo-bot
```

## Viewing Logs

```bash
# systemd journal
sudo journalctl -u hormigueo-bot -f

# or the bot log file (if configured)
tail -f /home/pi/hormigueo/bot.log
```
