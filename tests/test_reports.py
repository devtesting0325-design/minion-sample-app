from stockroom import Inventory
from stockroom.reports import LowStockLine, format_low_stock, low_stock


def test_low_stock_uses_default_threshold(inventory: Inventory) -> None:
    assert low_stock(inventory) == [
        LowStockLine("DRILL-10", "10mm drill bit", 5),
        LowStockLine("NUT-M6", "M6 nut", 4),
    ]


def test_low_stock_with_custom_threshold(inventory: Inventory) -> None:
    assert [line.sku for line in low_stock(inventory, threshold=4)] == ["NUT-M6"]


def test_format_low_stock_table(inventory: Inventory) -> None:
    text = format_low_stock(low_stock(inventory))
    lines = text.splitlines()
    assert lines[0].split() == ["SKU", "QTY", "NAME"]
    assert lines[1].split()[:2] == ["DRILL-10", "5"]
    assert len(lines) == 3


def test_format_low_stock_when_nothing_is_low() -> None:
    assert format_low_stock([]) == "No products are low on stock."


def _make_inventory(items: list[tuple[str, int, str]]) -> Inventory:
    from decimal import Decimal

    from stockroom import Product

    inv = Inventory()
    for sku, qty, price in items:
        inv.add_product(Product(sku=sku, name=sku.lower(), unit_price=Decimal(price)), qty)
    return inv


def test_value_by_product_sorted_by_value_desc(inventory: Inventory) -> None:
    from decimal import Decimal

    from stockroom.reports import ValueLine, value_by_product

    lines = value_by_product(inventory)
    assert [line.sku for line in lines] == ["DRILL-10", "BOLT-M6", "NUT-M6"]
    assert lines[0] == ValueLine("DRILL-10", 5, Decimal("7.50"), Decimal("37.50"))


def test_value_by_product_ties_sorted_by_sku() -> None:
    from stockroom.reports import value_by_product

    inv = _make_inventory([("B", 2, "1.00"), ("A", 1, "2.00"), ("C", 1, "5.00")])
    assert [line.sku for line in value_by_product(inv)] == ["C", "A", "B"]


def test_value_by_product_includes_zero_stock() -> None:
    from decimal import Decimal

    from stockroom.reports import value_by_product

    inv = _make_inventory([("A", 3, "1.00"), ("Z", 0, "9.99")])
    lines = value_by_product(inv)
    assert [line.sku for line in lines] == ["A", "Z"]
    assert lines[-1].value == Decimal("0.00")
    assert lines[-1].quantity == 0


def test_value_by_product_empty() -> None:
    from stockroom.reports import value_by_product

    assert value_by_product(Inventory()) == []


def test_format_value_by_product_table(inventory: Inventory) -> None:
    from stockroom.reports import format_value_by_product, value_by_product

    text = format_value_by_product(value_by_product(inventory))
    lines = text.splitlines()
    assert len(lines) == 5
    assert lines[0].split() == ["SKU", "QTY", "UNIT", "PRICE", "VALUE"]
    assert lines[1].split() == ["DRILL-10", "5", "7.50", "37.50"]
    assert lines[-1].split() == ["TOTAL", "67.90"]
    assert not text.endswith("\n")


def test_format_value_by_product_empty() -> None:
    from stockroom.reports import format_value_by_product

    assert format_value_by_product([]) == "No products in the inventory."


def test_search_products_sorted_by_sku(inventory: Inventory) -> None:
    from stockroom.reports import search_products

    assert search_products(inventory, "m6") == [
        LowStockLine("BOLT-M6", "M6 bolt", 120),
        LowStockLine("NUT-M6", "M6 nut", 4),
    ]


def test_search_products_case_insensitive(inventory: Inventory) -> None:
    from stockroom.reports import search_products

    assert [line.sku for line in search_products(inventory, "NUT")] == ["NUT-M6"]
    assert [line.sku for line in search_products(inventory, "10MM")] == ["DRILL-10"]


def test_search_products_no_match_returns_empty(inventory: Inventory) -> None:
    from stockroom.reports import search_products

    assert search_products(inventory, "zzz") == []


def test_search_products_blank_raises(inventory: Inventory) -> None:
    import pytest

    from stockroom.reports import search_products

    for text in ("", "   "):
        with pytest.raises(ValueError, match="search text can't be blank"):
            search_products(inventory, text)


def test_format_search_empty() -> None:
    from stockroom.reports import format_search

    assert format_search([]) == "No matching products."


def test_format_search_lines() -> None:
    from stockroom.reports import format_search

    text = format_search([LowStockLine("A-1", "Alpha", 3), LowStockLine("B-2", "Beta", 0)])
    assert text == "A-1  Alpha  3\nB-2  Beta  0"
