import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime
from bot.services.sheets import SheetsService
from bot.models import Spend, Budget

@pytest.fixture
def mock_gspread():
    with patch("bot.services.sheets.gspread") as mock_gspread, \
         patch("bot.services.sheets.load_credentials_from_file") as mock_creds:
        mock_client = MagicMock()
        mock_gspread.authorize.return_value = mock_client
        mock_creds.return_value = (MagicMock(), None)
        yield mock_gspread, mock_client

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