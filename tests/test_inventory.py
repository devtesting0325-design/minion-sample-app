from decimal import Decimal

import pytest

from stockroom import Inventory, Product, UnknownProductError
from stockroom.errors import DuplicateProductError


def test_add_and_get_product(inventory: Inventory) -> None:
    assert inventory.get("bolt-m6").name == "M6 bolt"
    assert inventory.quantity("BOLT-M6") == 120


def test_duplicate_product_is_rejected(inventory: Inventory) -> None:
    with pytest.raises(DuplicateProductError):
        inventory.add_product(Product(sku="BOLT-M6", name="again", unit_price=Decimal("1.00")))


def test_negative_initial_quantity_is_rejected() -> None:
    with pytest.raises(ValueError):
        Inventory().add_product(Product(sku="A1", name="a", unit_price=Decimal("1.00")), -1)


def test_unknown_product_raises(inventory: Inventory) -> None:
    with pytest.raises(UnknownProductError) as exc:
        inventory.get("NOPE")
    assert exc.value.sku == "NOPE"


def test_receive_adds_stock(inventory: Inventory) -> None:
    assert inventory.receive("NUT-M6", 50) == 54
    assert inventory.quantity("NUT-M6") == 54


@pytest.mark.parametrize("qty", [0, -3])
def test_receive_requires_positive_quantity(inventory: Inventory, qty: int) -> None:
    with pytest.raises(ValueError):
        inventory.receive("NUT-M6", qty)


def test_ship_removes_stock(inventory: Inventory) -> None:
    assert inventory.ship("BOLT-M6", 20) == 100
    assert inventory.quantity("BOLT-M6") == 100


def test_ship_unknown_product_raises(inventory: Inventory) -> None:
    with pytest.raises(UnknownProductError):
        inventory.ship("NOPE", 1)


def test_products_are_sorted_by_sku(inventory: Inventory) -> None:
    assert [p.sku for p in inventory.products()] == ["BOLT-M6", "DRILL-10", "NUT-M6"]


def test_stock_values(inventory: Inventory) -> None:
    assert inventory.stock_value("BOLT-M6") == Decimal("30.00")
    assert inventory.total_value() == Decimal("30.00") + Decimal("0.40") + Decimal("37.50")
