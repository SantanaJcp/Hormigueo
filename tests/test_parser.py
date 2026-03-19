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