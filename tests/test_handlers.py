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