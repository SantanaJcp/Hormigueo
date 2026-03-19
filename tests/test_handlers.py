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

    await handler.handle(update, MagicMock())

    update.message.reply_text.assert_called_once()
    call_args = update.message.reply_text.call_args[0][0]
    assert "1,500" in call_args
    assert "Supermercado" in call_args
    mock_sheets.append_spend.assert_called_once()

@pytest.mark.asyncio
async def test_budget_handler_presupuesto(mock_sheets):
    from bot.handlers.budget import BudgetHandler
    from unittest.mock import MagicMock
    mock_budget = MagicMock()
    mock_budget.category = "Supermercado"
    mock_budget.monthly_limit = 5000
    mock_sheets.load_budgets.return_value = [mock_budget]
    mock_sheets.get_spends_this_month.return_value = []

    handler = BudgetHandler(mock_sheets)
    update = MagicMock()
    update.message.reply_text = AsyncMock()
    await handler.handle_presupuesto(update, MagicMock())
    update.message.reply_text.assert_called_once()

@pytest.mark.asyncio
async def test_summary_handler_resumen(mock_sheets):
    from bot.handlers.summary import SummaryHandler
    from bot.services.alerts import AlertEngine
    from unittest.mock import MagicMock
    mock_budget = MagicMock()
    mock_budget.category = "Supermercado"
    mock_budget.monthly_limit = 5000
    mock_budget.spent = 0
    mock_budget.is_over_budget.return_value = False
    mock_sheets.load_budgets.return_value = [mock_budget]
    mock_sheets.get_spends_this_month.return_value = []
    engine = AlertEngine()
    handler = SummaryHandler(mock_sheets, engine)
    update = MagicMock()
    update.message.reply_text = AsyncMock()
    await handler.handle_resumen(update, MagicMock())
    update.message.reply_text.assert_called_once()

@pytest.mark.asyncio
async def test_alerts_handler_status(mock_sheets):
    from bot.handlers.alerts import AlertsHandler
    from bot.services.alerts import AlertEngine
    mock_sheets.load_budgets.return_value = []
    mock_sheets.get_spends_this_month.return_value = []
    engine = AlertEngine()
    handler = AlertsHandler(mock_sheets, engine)
    update = MagicMock()
    update.message.reply_text = AsyncMock()
    await handler.handle_alert_status(update, MagicMock())
    update.message.reply_text.assert_called_once()

@pytest.mark.asyncio
async def test_redistribution_handler(mock_sheets):
    from bot.handlers.redistribution import RedistributionHandler
    from unittest.mock import MagicMock
    mock_budget = MagicMock()
    mock_budget.category = "Supermercado"
    mock_budget.monthly_limit = 5000
    mock_budget.spent = 6000
    mock_budget.is_over_budget.return_value = True
    mock_sheets.load_budgets.return_value = [mock_budget]
    mock_sheets.get_spends_this_month.return_value = []
    handler = RedistributionHandler(mock_sheets)
    update = MagicMock()
    update.message.reply_text = AsyncMock()
    await handler.handle_redistribute(update, MagicMock())
    update.message.reply_text.assert_called_once()
    assert "Sobre presupuesto" in update.message.reply_text.call_args[0][0]