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


def _with_level(level: int) -> Inventory:
    from stockroom import Product

    inv = Inventory()
    inv.add_product(
        Product(sku="BOLT-M6", name="M6 bolt", unit_price=Decimal("0.25"), reorder_level=level),  # type: ignore[call-arg]
        120,
    )
    return inv


def test_reorder_level_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "inv.json"
    storage.save(_with_level(200), path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == 1
    assert data["products"][0]["reorder_level"] == 200
    loaded = storage.load(path)
    assert loaded.get("BOLT-M6").reorder_level == 200  # type: ignore[attr-defined]
    assert loaded.quantity("BOLT-M6") == 120


def test_no_reorder_level_key_when_unset(inventory: Inventory, tmp_path: Path) -> None:
    path = tmp_path / "inv.json"
    storage.save(inventory, path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert all("reorder_level" not in entry for entry in data["products"])


def test_load_file_without_reorder_level() -> None:
    inv = storage.load_data(
        {"version": 1, "products": [{"sku": "A", "name": "a", "unit_price": "1.00", "quantity": 1}]}
    )
    assert inv.get("A").reorder_level is None  # type: ignore[attr-defined]


def test_load_negative_reorder_level_is_rejected() -> None:
    with pytest.raises(ValueError):
        storage.load_data(
            {
                "version": 1,
                "products": [
                    {
                        "sku": "A",
                        "name": "a",
                        "unit_price": "1.00",
                        "reorder_level": -1,
                        "quantity": 1,
                    }
                ],
            }
        )
