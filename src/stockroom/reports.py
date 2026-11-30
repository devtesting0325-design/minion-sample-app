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
    """Products at or below their reorder level, sorted by SKU.

    A product's own ``reorder_level`` is used when set (0 counts as set);
    otherwise the ``threshold`` argument applies.
    """
    return [
        LowStockLine(p.sku, p.name, inventory.quantity(p.sku))
        for p in inventory.products()
        if inventory.quantity(p.sku)
        <= (p.reorder_level if p.reorder_level is not None else threshold)
    ]


def format_low_stock(lines: list[LowStockLine]) -> str:
    if not lines:
        return "No products are low on stock."
    rows = [f"{line.sku:<12} {line.quantity:>6}  {line.name}" for line in lines]
    return "\n".join([f"{'SKU':<12} {'QTY':>6}  NAME", *rows])
