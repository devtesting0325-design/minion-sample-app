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


def _inventory_with_levels(levels: dict[str, int | None], quantities: dict[str, int]) -> Inventory:
    from decimal import Decimal

    from stockroom import Product

    inv = Inventory()
    for sku, qty in quantities.items():
        level = levels.get(sku)
        kwargs = {} if level is None else {"reorder_level": level}
        inv.add_product(Product(sku=sku, name=sku.lower(), unit_price=Decimal("1.00"), **kwargs), qty)
    return inv


def test_low_stock_uses_own_reorder_level() -> None:
    inv = _inventory_with_levels({"BOLT-M6": 200}, {"BOLT-M6": 120, "NUT-M6": 50})
    assert [line.sku for line in low_stock(inv)] == ["BOLT-M6"]


def test_low_stock_reorder_level_overrides_threshold_both_ways() -> None:
    inv = _inventory_with_levels(
        {"DRILL-10": 2, "BOLT-M6": 120},
        {"DRILL-10": 5, "BOLT-M6": 120, "NUT-M6": 8},
    )
    # DRILL-10 (qty 5, level 2) is not listed even with a high threshold;
    # BOLT-M6 (qty == level) is listed at the boundary; NUT-M6 uses the threshold.
    assert [line.sku for line in low_stock(inv, threshold=10)] == ["BOLT-M6", "NUT-M6"]
    assert [line.sku for line in low_stock(inv, threshold=1)] == ["BOLT-M6"]


def test_low_stock_zero_reorder_level() -> None:
    inv = _inventory_with_levels({"A": 0, "B": 0}, {"A": 0, "B": 1})
    assert [line.sku for line in low_stock(inv, threshold=5)] == ["A"]


def test_low_stock_without_level_unchanged(inventory: Inventory) -> None:
    assert [line.sku for line in low_stock(inventory)] == ["DRILL-10", "NUT-M6"]
    assert [line.sku for line in low_stock(inventory, threshold=4)] == ["NUT-M6"]
    assert [line.sku for line in low_stock(inventory, threshold=200)] == [
        "BOLT-M6",
        "DRILL-10",
        "NUT-M6",
    ]
