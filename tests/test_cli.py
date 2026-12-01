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


def test_search_command_match(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "search", "bolt"]) == 0
    assert capsys.readouterr().out == "BOLT-M6  M6 bolt  120\n"


def test_search_command_multiple_sorted(
    inv_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--file", str(inv_file), "search", "m6"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "BOLT-M6  M6 bolt  120",
        "NUT-M6  M6 nut  4",
    ]


def test_search_command_case_insensitive(
    inv_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--file", str(inv_file), "search", "BOLT"]) == 0
    assert capsys.readouterr().out == "BOLT-M6  M6 bolt  120\n"
    assert main(["--file", str(inv_file), "search", "10MM"]) == 0
    assert capsys.readouterr().out == "DRILL-10  10mm drill bit  5\n"


def test_search_command_no_match(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "search", "zzz"]) == 0
    assert capsys.readouterr().out == "No matching products.\n"


@pytest.mark.parametrize("text", ["", "   "])
def test_search_command_blank_text(
    inv_file: Path, capsys: pytest.CaptureFixture[str], text: str
) -> None:
    assert main(["--file", str(inv_file), "search", text]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error:")
    assert "blank" in captured.err
    assert captured.out == ""
