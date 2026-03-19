# Google Sheets Setup Guide

This guide walks you through setting up the Google Sheet that serves as the bot's backend for budgets and spending logs.

---

## Step 1: Create a New Google Sheet

1. Go to [sheets.google.com](https://sheets.google.com)
2. Click **Blank** to create a new spreadsheet
3. Name it: `Presupuesto 2026 — Santana & Nathaly`
4. Copy the **Sheet ID** from the URL:
   ```
   https://docs.google.com/spreadsheets/d/[THIS_PART_HERE]/edit
   ```
   You'll need this for the `GOOGLE_SHEETS_ID` environment variable.

---

## Step 2: Create the `Presupuesto 2026` Tab

1. In your new sheet, the default tab is named "Sheet1"
2. **Rename** it to: `Presupuesto 2026`
3. Add this header row (Row 1):

| A | B | C | D |
|---|---|---|---|
| Categoría | Budget Mensual | Umbral Alerta (%) | Activo |

4. Add your budget categories in rows below. Example:

| Categoría | Budget Mensual | Umbral Alerta (%) | Activo |
|---|---|---|---|
| Supermercado | 5000 | 70 | 1 |
| Gasolina | 3000 | 70 | 1 |
| Restaurantes | 2000 | 70 | 1 |
| Alquiler | 33000 | 70 | 1 |
| Gas | 600 | 70 | 1 |
| Energía Eléctrica | 1500 | 70 | 1 |
| Teléfono casa / Internet | 3185 | 70 | 1 |
| Celulares | 900 | 70 | 1 |
| Otros gastos Vivienda | 4500 | 70 | 1 |
| Transporte | 1000 | 70 | 1 |
| Ropa | 1500 | 70 | 1 |
| Salud | 1000 | 70 | 1 |
| Entretenimiento | 500 | 70 | 1 |
| Educación | 1000 | 70 | 1 |
| Ofrendas | 500 | 70 | 1 |
| Fondo de ahorro | 30000 | 70 | 1 |
| Vacaciones | 5000 | 70 | 1 |

**Notes:**
- `Budget Mensual` is in Dominican Pesos (RD$)
- `Umbral Alerta (%)` — percentage threshold for first alert (default: 70). Set to 0 to disable alerts for that category.
- `Activo` — set to `1` to include the category, `0` to exclude it

---

## Step 3: Create the `Gastos` Tab

1. Click the **+** button to add a new tab
2. Rename it to: `Gastos`
3. Add this header row (Row 1):

| A | B | C | D | E | F |
|---|---|---|---|---|---|
| Timestamp | Persona | Categoría | Monto | Nota | Mensaje Original |

**Note:** The bot appends rows to this sheet automatically. You don't need to add any data manually here.

---

## Step 4: Set Up the Google Cloud Project (Service Account)

The bot uses a **Google Service Account** to access your sheet. Here's how to create one:

### 4.1 Create a Google Cloud Project

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Click **Select a project** → **New Project**
3. Name it: `hormigueo-budget-bot`
4. Click **Create**

### 4.2 Enable Google Sheets API

1. In the Google Cloud Console, go to **APIs & Services → Library**
2. Search for "Google Sheets API"
3. Click it and press **Enable**

### 4.3 Create a Service Account

1. Go to **APIs & Services → Credentials**
2. Click **+ Create Credentials → Service Account**
3. Name it: `hormigueo-bot`
4. Click **Create and Continue**
5. Skip the optional steps, click **Done**

### 4.4 Generate a Key (JSON)

1. Click on your new service account
2. Go to the **Keys** tab
3. Click **Add Key → Create New Key**
4. Choose **JSON** and click **Create**
5. The JSON file downloads automatically — rename it to `credentials.json`

### 4.5 Share Your Sheet with the Service Account

1. Open your Google Sheet
2. Click **Share** in the top right
3. In the **Share with people and groups** field, paste the service account email:
   ```
   hormigueo-bot@[YOUR_PROJECT_ID].iam.gserviceaccount.com
   ```
   (Find this email on the service account details page under **Email**)
4. Set as **Editor**
5. Click **Send**

---

## Step 5: Put Credentials on Your Pi

1. Copy `credentials.json` to your Raspberry Pi:
   ```bash
   scp credentials.json pi@<PI_IP>:/home/pi/hormigueo/credentials.json
   ```

2. Verify it works by running the bot briefly:
   ```bash
   cd /home/pi/hormigueo
   source venv/bin/activate
   python -c "from bot.services.sheets import SheetsService; print('OK')"
   ```

---

## Step 6: Verify the Sheet Structure

Your final sheet should have:

```
📊 Presupuesto 2026 — Santana & Nathaly
├── Presupuesto 2026  (tab 1)
│   └── columns: Categoría | Budget Mensual | Umbral Alerta (%) | Activo
└── Gastos           (tab 2)
    └── columns: Timestamp | Persona | Categoría | Monto | Nota | Mensaje Original
```

The bot reads from `Presupuesto 2026` and appends to `Gastos`.

---

## Troubleshooting

### "Spreadsheet not found"
- Check `GOOGLE_SHEETS_ID` in `.env` — make sure it matches the ID from the sheet URL
- Make sure the sheet is shared with the service account email

### "credentials.json not found"
- Check `GOOGLE_CREDENTIALS_FILE` in `.env` — should be just the filename if it's in the project directory
- Full path if elsewhere: `/home/pi/hormigueo/credentials.json`

### Sheet is read-only or append fails
- The service account needs **Editor** access (not Viewer)
- Re-share the sheet and make sure the email ends in `@iam.gserviceaccount.com`

### Bot says "No pude cargar los presupuestos"
- Check the tab is named exactly `Presupuesto 2026` (case-sensitive)
- Check column headers match exactly: `Categoría`, `Budget Mensual`, `Umbral Alerta (%)`, `Activo`
