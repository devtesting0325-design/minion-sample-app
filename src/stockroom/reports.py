"""Reports over an inventory."""

from dataclasses import dataclass
from decimal import Decimal

from stockroom.inventory import Inventory

DEFAULT_LOW_STOCK_THRESHOLD = 5


@dataclass(frozen=True)
class LowStockLine:
    sku: str
    name: str
    quantity: int


def low_stock(
    inventory: Inventory, threshold: int = DEFAULT_LOW_STOCK_THRESHOLD
) -> list[LowStockLine]:
    """Products whose quantity is at or below the threshold, sorted by SKU."""
    return [
        LowStockLine(p.sku, p.name, inventory.quantity(p.sku))
        for p in inventory.products()
        if inventory.quantity(p.sku) <= threshold
    ]


def format_low_stock(lines: list[LowStockLine]) -> str:
    if not lines:
        return "No products are low on stock."
    rows = [f"{line.sku:<12} {line.quantity:>6}  {line.name}" for line in lines]
    return "\n".join([f"{'SKU':<12} {'QTY':>6}  NAME", *rows])


def search_products(inventory: Inventory, text: str) -> list[LowStockLine]:
    """Products whose name contains the text (ignoring case), sorted by SKU."""
    if text.strip() == "":
        raise ValueError("search text can't be blank")
    needle = text.casefold()
    return [
        LowStockLine(p.sku, p.name, inventory.quantity(p.sku))
        for p in inventory.products()
        if needle in p.name.casefold()
    ]


def format_search(lines: list[LowStockLine]) -> str:
    if not lines:
        return "No matching products."
    return "\n".join(f"{l.sku}  {l.name}  {l.quantity}" for l in lines)


@dataclass(frozen=True)
class ValueLine:
    sku: str
    quantity: int
    unit_price: Decimal
    value: Decimal


def value_by_product(inventory: Inventory) -> list[ValueLine]:
    """Stock value per product, highest value first, ties sorted by SKU."""
    lines = [
        ValueLine(
            p.sku,
            inventory.quantity(p.sku),
            p.unit_price,
            inventory.stock_value(p.sku).quantize(Decimal("0.01")),
        )
        for p in inventory.products()
    ]
    return sorted(lines, key=lambda line: (-line.value, line.sku))


def format_value_by_product(lines: list[ValueLine]) -> str:
    if not lines:
        return "No products in the inventory."
    header = f"{'SKU':<12} {'QTY':>6} {'UNIT PRICE':>10} {'VALUE':>12}"
    rows = [
        f"{l.sku:<12} {l.quantity:>6} {l.unit_price:>10.2f} {l.value:>12.2f}" for l in lines
    ]
    total = sum((l.value for l in lines), Decimal("0.00"))
    return "\n".join([header, *rows, f"{'TOTAL':<12} {'':>6} {'':>10} {total:>12.2f}"])
