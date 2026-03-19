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