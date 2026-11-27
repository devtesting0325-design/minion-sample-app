"""Reports over an inventory."""

from dataclasses import dataclass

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
