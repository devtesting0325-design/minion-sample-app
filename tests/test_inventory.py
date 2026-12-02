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


def test_ship_more_than_on_hand_raises(inventory: Inventory) -> None:
    import stockroom
    from stockroom.errors import StockroomError

    with pytest.raises(stockroom.InsufficientStockError) as exc:
        inventory.ship("NUT-M6", 10)
    assert isinstance(exc.value, StockroomError)


def test_insufficient_stock_error_attributes_and_message(inventory: Inventory) -> None:
    import stockroom

    with pytest.raises(stockroom.InsufficientStockError) as exc:
        inventory.ship("NUT-M6", 10)
    assert exc.value.sku == "NUT-M6"
    assert exc.value.requested == 10
    assert exc.value.available == 4
    msg = str(exc.value)
    assert "NUT-M6" in msg and "10" in msg and "4" in msg


def test_ship_insufficient_leaves_stock_unchanged(inventory: Inventory) -> None:
    import stockroom

    with pytest.raises(stockroom.InsufficientStockError):
        inventory.ship("NUT-M6", 10)
    assert inventory.quantity("NUT-M6") == 4


def test_ship_exact_quantity_leaves_zero(inventory: Inventory) -> None:
    assert inventory.ship("NUT-M6", 4) == 0
    assert inventory.quantity("NUT-M6") == 0


@pytest.mark.parametrize("quantity", [0, -1, -5])
def test_ship_requires_positive_quantity(inventory: Inventory, quantity: int) -> None:
    with pytest.raises(ValueError):
        inventory.ship("NUT-M6", quantity)
    assert inventory.quantity("NUT-M6") == 4


def test_insufficient_stock_error_importable_from_package() -> None:
    import stockroom

    assert stockroom.InsufficientStockError is not None
    assert "InsufficientStockError" in stockroom.__all__


def test_remove_product_removes(inventory: Inventory) -> None:
    inventory.ship("NUT-M6", 4)
    inventory.remove_product("nut-m6")
    with pytest.raises(UnknownProductError):
        inventory.get("NUT-M6")
    assert "NUT-M6" not in [p.sku for p in inventory.products()]
    assert inventory.quantity("BOLT-M6") == 120
    assert inventory.quantity("DRILL-10") == 5


def test_remove_product_unknown_raises(inventory: Inventory) -> None:
    with pytest.raises(UnknownProductError):
        inventory.remove_product("NOPE")


def test_remove_product_with_stock_raises(inventory: Inventory) -> None:
    from stockroom.errors import ProductHasStockError

    with pytest.raises(ProductHasStockError) as exc:
        inventory.remove_product("BOLT-M6")
    assert "BOLT-M6" in str(exc.value) and "120" in str(exc.value)
    assert inventory.get("BOLT-M6").name == "M6 bolt"
    assert inventory.quantity("BOLT-M6") == 120


def test_remove_product_keeps_total_value(inventory: Inventory) -> None:
    inventory.ship("NUT-M6", 4)
    assert inventory.total_value() == Decimal("67.50")
    inventory.remove_product("NUT-M6")
    assert inventory.total_value() == Decimal("67.50")


def test_remove_product_allows_re_adding(inventory: Inventory) -> None:
    inventory.ship("NUT-M6", 4)
    inventory.remove_product("NUT-M6")
    inventory.add_product(Product(sku="NUT-M6", name="M6 nut", unit_price=Decimal("0.10")), 3)
    assert inventory.quantity("NUT-M6") == 3
