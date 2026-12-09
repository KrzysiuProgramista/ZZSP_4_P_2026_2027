import pytest

from application.use_cases import (
    BulkOrderStrategy,
    OrderContext,
    PlaceOrderUseCase,
    StandardPricingStrategy,
    VipDiscountStrategy,
)


def test_standard_pricing() -> None:
    use_case = PlaceOrderUseCase(StandardPricingStrategy())
    order = OrderContext(amount=123.456, is_vip=True, items_count=5)
    assert use_case.execute(order) == 123.46


def test_default_pricing_uses_standard_strategy() -> None:
    use_case = PlaceOrderUseCase()
    order = OrderContext(amount=80.0, is_vip=True, items_count=5)
    assert use_case.execute(order) == 80.0


def test_vip_discount_for_vip_user() -> None:
    use_case = PlaceOrderUseCase(VipDiscountStrategy(discount_rate=0.15))
    order = OrderContext(amount=200.0, is_vip=True, items_count=1)
    assert use_case.execute(order) == 170.0


def test_vip_discount_ignored_for_regular_user() -> None:
    use_case = PlaceOrderUseCase(VipDiscountStrategy(discount_rate=0.15))
    order = OrderContext(amount=200.0, is_vip=False, items_count=1)
    assert use_case.execute(order) == 200.0


def test_bulk_discount_when_threshold_reached() -> None:
    use_case = PlaceOrderUseCase(BulkOrderStrategy(min_items=3, discount_rate=0.10))
    order = OrderContext(amount=100.0, items_count=3)
    assert use_case.execute(order) == 90.0


def test_bulk_discount_below_threshold() -> None:
    use_case = PlaceOrderUseCase(BulkOrderStrategy(min_items=3, discount_rate=0.10))
    order = OrderContext(amount=100.0, items_count=2)
    assert use_case.execute(order) == 100.0


def test_invalid_discount_rate_raises() -> None:
    with pytest.raises(ValueError):
        VipDiscountStrategy(discount_rate=1.5)