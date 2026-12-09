from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class OrderContext:
    amount: float
    is_vip: bool = False
    items_count: int = 1


class PricingStrategy(Protocol):
    def calculate_total(self, order: OrderContext) -> float: ...


class StandardPricingStrategy:
    def calculate_total(self, order: OrderContext) -> float:
        return round(max(0.0, order.amount), 2)


class VipDiscountStrategy:
    def __init__(self, discount_rate: float = 0.10) -> None:
        if not 0.0 <= discount_rate <= 1.0:
            raise ValueError("discount_rate must be between 0.0 and 1.0")
        self.discount_rate = discount_rate

    def calculate_total(self, order: OrderContext) -> float:
        base = max(0.0, order.amount)
        if not order.is_vip:
            return round(base, 2)
        return round(base * (1.0 - self.discount_rate), 2)


class BulkOrderStrategy:
    def __init__(self, min_items: int = 3, discount_rate: float = 0.05) -> None:
        if min_items < 1:
            raise ValueError("min_items must be at least 1")
        if not 0.0 <= discount_rate <= 1.0:
            raise ValueError("discount_rate must be between 0.0 and 1.0")
        self.min_items = min_items
        self.discount_rate = discount_rate

    def calculate_total(self, order: OrderContext) -> float:
        base = max(0.0, order.amount)
        if order.items_count < self.min_items:
            return round(base, 2)
        return round(base * (1.0 - self.discount_rate), 2)


class PlaceOrderUseCase:
    def __init__(self, pricing_strategy: PricingStrategy | None = None) -> None:
        self.pricing_strategy: PricingStrategy = (
            pricing_strategy if pricing_strategy is not None else StandardPricingStrategy()
        )

    def execute(self, order: OrderContext) -> float:
        return self.pricing_strategy.calculate_total(order)