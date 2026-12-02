"""The inventory: products and how many of each are in stock."""

from decimal import Decimal

from stockroom.errors import (
    DuplicateProductError,
    InsufficientStockError,
    ProductHasStockError,
    UnknownProductError,
)
from stockroom.models import Product


class Inventory:
    """Holds products and their on-hand quantities."""

    def __init__(self) -> None:
        self._products: dict[str, Product] = {}
        self._quantities: dict[str, int] = {}

    def add_product(self, product: Product, quantity: int = 0) -> None:
        if product.sku in self._products:
            raise DuplicateProductError(product.sku)
        if quantity < 0:
            raise ValueError("initial quantity can't be negative")
        self._products[product.sku] = product
        self._quantities[product.sku] = quantity

    def get(self, sku: str) -> Product:
        try:
            return self._products[sku.upper()]
        except KeyError:
            raise UnknownProductError(sku) from None

    def quantity(self, sku: str) -> int:
        return self._quantities[self.get(sku).sku]

    def receive(self, sku: str, quantity: int) -> int:
        """Add received stock. Returns the new quantity."""
        if quantity <= 0:
            raise ValueError("received quantity must be positive")
        product = self.get(sku)
        self._quantities[product.sku] += quantity
        return self._quantities[product.sku]

    def ship(self, sku: str, quantity: int) -> int:
        """Remove shipped stock. Returns the new quantity.

        Raises ValueError if quantity isn't positive, and InsufficientStockError
        if it exceeds the quantity on hand (stock is left unchanged).
        """
        if quantity <= 0:
            raise ValueError("shipped quantity must be positive")
        product = self.get(sku)
        available = self._quantities[product.sku]
        if quantity > available:
            raise InsufficientStockError(product.sku, quantity, available)
        self._quantities[product.sku] -= quantity
        return self._quantities[product.sku]

    def remove_product(self, sku: str) -> None:
        """Remove a product that has no stock.

        Raises UnknownProductError if the SKU isn't known, and
        ProductHasStockError if stock is on hand (nothing is changed).
        """
        product = self.get(sku)
        quantity = self._quantities[product.sku]
        if quantity > 0:
            raise ProductHasStockError(product.sku, quantity)
        del self._products[product.sku]
        del self._quantities[product.sku]

    def products(self) -> list[Product]:
        """All products, sorted by SKU."""
        return sorted(self._products.values(), key=lambda p: p.sku)

    def stock_value(self, sku: str) -> Decimal:
        product = self.get(sku)
        return product.unit_price * self._quantities[product.sku]

    def total_value(self) -> Decimal:
        return sum((self.stock_value(p.sku) for p in self.products()), Decimal("0"))
