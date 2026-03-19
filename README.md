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
