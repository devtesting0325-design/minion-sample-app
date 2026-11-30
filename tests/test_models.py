from decimal import Decimal

import pytest
from pydantic import ValidationError

from stockroom import Product


def test_sku_is_normalised_to_upper_case() -> None:
    assert Product(sku=" bolt-m6 ", name="M6 bolt", unit_price=Decimal("0.25")).sku == "BOLT-M6"


@pytest.mark.parametrize("sku", ["", "BOLT M6", "BOLT_M6", "X" * 33])
def test_invalid_skus_are_rejected(sku: str) -> None:
    with pytest.raises(ValidationError):
        Product(sku=sku, name="thing", unit_price=Decimal("1.00"))


def test_negative_price_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Product(sku="A1", name="thing", unit_price=Decimal("-0.01"))


def test_price_allows_at_most_two_decimal_places() -> None:
    with pytest.raises(ValidationError):
        Product(sku="A1", name="thing", unit_price=Decimal("1.001"))


def test_product_is_immutable() -> None:
    product = Product(sku="A1", name="thing", unit_price=Decimal("1.00"))
    with pytest.raises(ValidationError):
        product.name = "other"  # type: ignore[misc]


def test_reorder_level_defaults_to_none() -> None:
    product = Product(sku="A1", name="thing", unit_price=Decimal("1.00"))
    assert product.reorder_level is None  # type: ignore[attr-defined]


@pytest.mark.parametrize("level", [0, 300])
def test_reorder_level_accepts_zero_and_positive(level: int) -> None:
    product = Product(sku="A1", name="thing", unit_price=Decimal("1.00"), reorder_level=level)  # type: ignore[call-arg]
    assert product.reorder_level == level  # type: ignore[attr-defined]


def test_negative_reorder_level_is_rejected() -> None:
    with pytest.raises(ValueError):
        Product(sku="A1", name="thing", unit_price=Decimal("1.00"), reorder_level=-1)  # type: ignore[call-arg]


def test_non_integer_reorder_level_is_rejected() -> None:
    with pytest.raises(ValueError):
        Product(sku="A1", name="thing", unit_price=Decimal("1.00"), reorder_level=2.5)  # type: ignore[call-arg]
