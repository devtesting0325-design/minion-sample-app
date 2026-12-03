"""Exceptions raised by stockroom."""


class StockroomError(Exception):
    """Base class for all stockroom errors."""


class DeliveryFileError(StockroomError):
    """Raised when a delivery CSV can't be read or is malformed."""


class UnknownProductError(StockroomError):
    """Raised when an operation refers to a SKU that isn't in the inventory."""

    def __init__(self, sku: str) -> None:
        super().__init__(f"unknown product: {sku}")
        self.sku = sku


class InsufficientStockError(StockroomError):
    """Raised when shipping more than the quantity on hand."""

    def __init__(self, sku: str, requested: int, available: int) -> None:
        super().__init__(
            f"insufficient stock for {sku}: requested {requested}, available {available}"
        )
        self.sku = sku
        self.requested = requested
        self.available = available


class DuplicateProductError(StockroomError):
    """Raised when adding a product whose SKU already exists."""

    def __init__(self, sku: str) -> None:
        super().__init__(f"product already exists: {sku}")
        self.sku = sku
