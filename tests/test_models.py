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
