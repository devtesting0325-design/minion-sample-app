import json
from decimal import Decimal
from pathlib import Path

import pytest

from stockroom import Inventory, storage


def test_round_trip(inventory: Inventory, tmp_path: Path) -> None:
    path = tmp_path / "inv.json"
    storage.save(inventory, path)
    loaded = storage.load(path)
    assert [p.sku for p in loaded.products()] == [p.sku for p in inventory.products()]
    assert loaded.quantity("NUT-M6") == 4
    assert loaded.get("DRILL-10").unit_price == Decimal("7.50")


def test_saved_file_format(inventory: Inventory, tmp_path: Path) -> None:
    path = tmp_path / "inv.json"
    storage.save(inventory, path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == 1
    assert data["products"][0] == {
        "sku": "BOLT-M6",
        "name": "M6 bolt",
        "unit_price": "0.25",
        "quantity": 120,
    }


def test_unsupported_version_is_rejected() -> None:
    with pytest.raises(ValueError, match="unsupported"):
        storage.load_data({"version": 99, "products": []})
