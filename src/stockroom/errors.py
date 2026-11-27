"""Exceptions raised by stockroom."""


class StockroomError(Exception):
    """Base class for all stockroom errors."""


class UnknownProductError(StockroomError):
    """Raised when an operation refers to a SKU that isn't in the inventory."""

    def __init__(self, sku: str) -> None:
        super().__init__(f"unknown product: {sku}")
        self.sku = sku


class DuplicateProductError(StockroomError):
    """Raised when adding a product whose SKU already exists."""

    def __init__(self, sku: str) -> None:
        super().__init__(f"product already exists: {sku}")
        self.sku = sku
