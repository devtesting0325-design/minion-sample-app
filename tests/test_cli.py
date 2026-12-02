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


def test_value_by_product_command(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "value", "--by-product"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [ln.split()[0] for ln in lines[1:]] == ["DRILL-10", "BOLT-M6", "NUT-M6", "TOTAL"]
    assert lines[-1].endswith("67.90")


def test_value_without_flag_unchanged(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "value"]) == 0
    assert capsys.readouterr().out == "67.90\n"


def test_value_by_product_command_empty_inventory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "empty.json"
    storage.save(Inventory(), path)
    assert main(["--file", str(path), "value", "--by-product"]) == 0
    assert capsys.readouterr().out == "No products in the inventory.\n"


def test_ship_insufficient_stock_is_an_error(
    inv_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--file", str(inv_file), "ship", "NUT-M6", "10"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert "NUT-M6" in err and "10" in err and "4" in err
    assert storage.load(inv_file).quantity("NUT-M6") == 4


@pytest.mark.parametrize("qty", ["0", "-5"])
def test_ship_non_positive_is_an_error(
    inv_file: Path, capsys: pytest.CaptureFixture[str], qty: str
) -> None:
    assert main(["--file", str(inv_file), "ship", "NUT-M6", qty]) == 1
    assert capsys.readouterr().err.startswith("error:")
    assert storage.load(inv_file).quantity("NUT-M6") == 4


def test_ship_exact_quantity_saves(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "ship", "NUT-M6", "4"]) == 0
    assert capsys.readouterr().out.strip() == "NUT-M6: 0"
    assert storage.load(inv_file).quantity("NUT-M6") == 0


def test_remove_command_saves(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "ship", "NUT-M6", "4"]) == 0
    capsys.readouterr()
    assert main(["--file", str(inv_file), "remove", "nut-m6"]) == 0
    assert capsys.readouterr().out == "removed: NUT-M6\n"
    skus = [p.sku for p in storage.load(inv_file).products()]
    assert "NUT-M6" not in skus
    assert "BOLT-M6" in skus and "DRILL-10" in skus


def test_remove_unknown_product_is_an_error(
    inv_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = inv_file.read_text()
    assert main(["--file", str(inv_file), "remove", "NOPE"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert "unknown product" in err
    assert inv_file.read_text() == before


def test_remove_product_with_stock_is_an_error(
    inv_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--file", str(inv_file), "remove", "BOLT-M6"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert "BOLT-M6" in err and "120" in err and "zero" in err
    assert storage.load(inv_file).quantity("BOLT-M6") == 120
