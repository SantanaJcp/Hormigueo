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