"""Save and load an inventory as JSON."""

import json
from pathlib import Path

from stockroom.inventory import Inventory
from stockroom.models import Product

FORMAT_VERSION = 1


def dump(inventory: Inventory) -> dict:
    return {
        "version": FORMAT_VERSION,
        "products": [
            {
                **p.model_dump(mode="json", exclude_none=True),
                "quantity": inventory.quantity(p.sku),
            }
            for p in inventory.products()
        ],
    }


def load_data(data: dict) -> Inventory:
    if data.get("version") != FORMAT_VERSION:
        raise ValueError(f"unsupported inventory file version: {data.get('version')!r}")
    inventory = Inventory()
    for item in data["products"]:
        item = dict(item)
        quantity = item.pop("quantity")
        inventory.add_product(Product.model_validate(item), quantity)
    return inventory


def save(inventory: Inventory, path: Path) -> None:
    path.write_text(json.dumps(dump(inventory), indent=2) + "\n", encoding="utf-8")


def load(path: Path) -> Inventory:
    return load_data(json.loads(path.read_text(encoding="utf-8")))
