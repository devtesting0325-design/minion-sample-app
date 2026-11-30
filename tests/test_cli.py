from pathlib import Path

import pytest

from stockroom import Inventory, storage
from stockroom.__main__ import main


@pytest.fixture
def inv_file(inventory: Inventory, tmp_path: Path) -> Path:
    path = tmp_path / "inv.json"
    storage.save(inventory, path)
    return path


def test_low_stock_command(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "low-stock"]) == 0
    out = capsys.readouterr().out
    assert "NUT-M6" in out and "DRILL-10" in out and "BOLT-M6" not in out


def test_value_command(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "value"]) == 0
    assert capsys.readouterr().out.strip() == "67.90"


def test_receive_command_saves(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "receive", "nut-m6", "6"]) == 0
    assert capsys.readouterr().out.strip() == "NUT-M6: 10"
    assert storage.load(inv_file).quantity("NUT-M6") == 10


def test_unknown_product_is_an_error(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "ship", "NOPE", "1"]) == 1
    assert "unknown product" in capsys.readouterr().err


@pytest.fixture
def inv_file_with_levels(tmp_path: Path) -> Path:
    from decimal import Decimal

    from stockroom import Product

    inv = Inventory()
    inv.add_product(
        Product(sku="BOLT-M6", name="M6 bolt", unit_price=Decimal("0.25"), reorder_level=200),  # type: ignore[call-arg]
        120,
    )
    inv.add_product(Product(sku="NUT-M6", name="M6 nut", unit_price=Decimal("0.10")), 4)
    inv.add_product(
        Product(sku="DRILL-10", name="10mm drill bit", unit_price=Decimal("7.50"), reorder_level=2),  # type: ignore[call-arg]
        5,
    )
    path = tmp_path / "levels.json"
    storage.save(inv, path)
    return path


def test_low_stock_command_uses_reorder_level(
    inv_file_with_levels: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--file", str(inv_file_with_levels), "low-stock"]) == 0
    out = capsys.readouterr().out
    assert "BOLT-M6" in out and "NUT-M6" in out and "DRILL-10" not in out


def test_low_stock_threshold_applies_only_without_level(
    inv_file_with_levels: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--file", str(inv_file_with_levels), "low-stock", "--threshold", "1"]) == 0
    out = capsys.readouterr().out
    assert "BOLT-M6" in out and "NUT-M6" not in out and "DRILL-10" not in out
