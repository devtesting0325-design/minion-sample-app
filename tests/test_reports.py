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
