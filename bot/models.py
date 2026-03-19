"""Core data classes."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Spend:
    amount: float
    category: str
    person: str
    note: str = ""
    message: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    id: Optional[str] = None  # for local queue tracking


@dataclass
class Category:
    name: str
    aliases: list[str] = field(default_factory=list)
    alert_thresholds: list[float] = field(default_factory=lambda: [0.70, 0.90, 1.00])
    is_active: bool = True

    def matches(self, text: str) -> bool:
        text = text.lower().strip()
        if self.name.lower() == text:
            return True
        return any(alias.lower() == text for alias in self.aliases)


@dataclass
class Budget:
    category: str
    monthly_limit: float
    spent: float = 0.0
    alert_threshold: float = 0.70
    alerted_thresholds: set[float] = field(default_factory=set)
    alert_thresholds: list[float] = field(
        default_factory=lambda: [0.70, 0.90, 1.00]
    )

    @property
    def spent_ratio(self) -> float:
        if self.monthly_limit == 0:
            return 0.0
        return self.spent / self.monthly_limit

    def is_over_budget(self) -> bool:
        return self.spent > self.monthly_limit

    def should_alert(self, threshold: float) -> bool:
        return (
            threshold not in self.alerted_thresholds
            and self.spent_ratio >= threshold
        )

    def mark_alerted(self, threshold: float):
        self.alerted_thresholds.add(threshold)

    def reset_alerts(self):
        self.alerted_thresholds = set()


@dataclass
class Alert:
    kind: str  # "threshold" | "burn_rate" | "overspend_prediction"
    category: str
    threshold: float
    message: str
    created_at: datetime = field(default_factory=datetime.now)
