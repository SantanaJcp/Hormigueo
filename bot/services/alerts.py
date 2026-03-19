# bot/services/alerts.py
"""Alert engine: threshold, burn rate, overspend prediction."""
from datetime import datetime
from bot.models import Budget, Alert


class AlertEngine:
    def check_threshold_alerts(self, budgets: list[Budget]) -> list[Alert]:
        """Check if any budget crossed a new threshold."""
        alerts = []
        for budget in budgets:
            for threshold in budget.alert_thresholds:
                if budget.should_alert(threshold):
                    budget.mark_alerted(threshold)
                    pct = int(threshold * 100)
                    alerts.append(Alert(
                        kind="threshold",
                        category=budget.category,
                        threshold=threshold,
                        message=(
                            f"⚠️ Alerta: {budget.category} lleva {pct}% del presupuesto "
                            f"({budget.spent:,.0f}/{budget.monthly_limit:,.0f} RD$)"
                        ),
                    ))
        return alerts

    def check_burn_rate(self, budget: Budget, day_of_month: int, days_in_month: int) -> list[Alert]:
        """Check if current spending pace will exceed budget by month end."""
        if day_of_month == 0 or budget.monthly_limit == 0:
            return []
        daily_avg = budget.spent / day_of_month
        projected_total = daily_avg * days_in_month
        if projected_total > budget.monthly_limit:
            overspend = projected_total - budget.monthly_limit
            pct = int(budget.spent_ratio * 100)
            return [Alert(
                kind="burn_rate",
                category=budget.category,
                threshold=0.0,
                message=(
                    f"🔥 Ritmo de gasto: {budget.category} va para {pct}% del presupuesto "
                    f"este mes (RD$ {overspend:,.0f} de exceso proyectado)"
                ),
            )]
        return []

    def predict_overspend(self, budget: Budget, day_of_month: int, days_in_month: int) -> list[Alert]:
        """Predict the specific date when budget will be exceeded."""
        if day_of_month == 0 or budget.spent == 0 or budget.monthly_limit == 0:
            return []
        daily_rate = budget.spent / day_of_month
        if daily_rate == 0:
            return []
        days_until_exhausted = budget.monthly_limit / daily_rate
        if days_until_exhausted <= days_in_month:
            projected_date = datetime.now().replace(
                day=min(int(days_until_exhausted), days_in_month)
            )
            overspend = (daily_rate * days_in_month) - budget.monthly_limit
            return [Alert(
                kind="overspend_prediction",
                category=budget.category,
                threshold=1.0,
                message=(
                    f"📅 Proyección: {budget.category} excederá el presupuesto en "
                    f"~{projected_date.strftime('%d %b')} "
                    f"(RD$ {overspend:,.0f} de exceso si sigues así)"
                ),
            )]
        return []