from decimal import Decimal

import pytest

from stockroom import Inventory, Product


@pytest.fixture
def inventory() -> Inventory:
    inv = Inventory()
    inv.add_product(Product(sku="BOLT-M6", name="M6 bolt", unit_price=Decimal("0.25")), 120)
    inv.add_product(Product(sku="NUT-M6", name="M6 nut", unit_price=Decimal("0.10")), 4)
    inv.add_product(Product(sku="DRILL-10", name="10mm drill bit", unit_price=Decimal("7.50")), 5)
    return inv
