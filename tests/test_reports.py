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


def test_inventory_csv_header_and_rows(inventory: Inventory) -> None:
    import csv
    import io

    from stockroom.reports import inventory_csv

    rows = list(csv.reader(io.StringIO(inventory_csv(inventory))))
    assert rows[0] == ["sku", "name", "quantity", "unit_price", "stock_value"]
    assert rows[1:] == [
        ["BOLT-M6", "M6 bolt", "120", "0.25", "30.00"],
        ["DRILL-10", "10mm drill bit", "5", "7.50", "37.50"],
        ["NUT-M6", "M6 nut", "4", "0.10", "0.40"],
    ]


def test_inventory_csv_two_decimals() -> None:
    import csv
    import io

    from stockroom.reports import inventory_csv

    inv = _make_inventory([("A", 2, "3"), ("Z", 0, "9.99")])
    rows = list(csv.reader(io.StringIO(inventory_csv(inv))))
    assert rows[1][3:] == ["3.00", "6.00"]
    assert rows[2][3:] == ["9.99", "0.00"]


def test_inventory_csv_quoting(inventory: Inventory) -> None:
    import csv
    import io
    from decimal import Decimal

    from stockroom import Product
    from stockroom.reports import inventory_csv

    name = 'Bolt, M6 "long"'
    inventory.add_product(Product(sku="LONG", name=name, unit_price=Decimal("1.00")), 2)
    text = inventory_csv(inventory)
    assert '"Bolt, M6 ""long"""' in text
    rows = list(csv.DictReader(io.StringIO(text)))
    by_sku = {row["sku"]: row for row in rows}
    assert by_sku["LONG"]["name"] == name
    assert by_sku["LONG"]["stock_value"] == "2.00"
    assert len(rows) == 4


def test_inventory_csv_empty() -> None:
    from stockroom.reports import inventory_csv

    assert inventory_csv(Inventory()) == "sku,name,quantity,unit_price,stock_value\n"


def test_inventory_csv_empty_is_readable_header_only_csv() -> None:
    import csv
    import io

    from stockroom.reports import inventory_csv

    reader = csv.DictReader(io.StringIO(inventory_csv(Inventory())))
    assert reader.fieldnames == ["sku", "name", "quantity", "unit_price", "stock_value"]
    assert list(reader) == []
