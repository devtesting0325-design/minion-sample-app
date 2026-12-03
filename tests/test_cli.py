from decimal import Decimal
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


def _delivery(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "delivery.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_receive_file_adds_quantities(
    inv_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = _delivery(tmp_path, "sku,quantity\nNUT-M6,6\nbolt-m6,10\n")
    assert main(["--file", str(inv_file), "receive-file", str(csv_path)]) == 0
    assert capsys.readouterr().out.splitlines() == ["NUT-M6: 10", "BOLT-M6: 130"]
    loaded = storage.load(inv_file)
    assert loaded.quantity("NUT-M6") == 10
    assert loaded.quantity("BOLT-M6") == 130
    assert loaded.quantity("DRILL-10") == 5


def test_receive_file_repeated_sku(
    inv_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = _delivery(tmp_path, "sku,quantity\nNUT-M6,1\nNUT-M6,2\n")
    assert main(["--file", str(inv_file), "receive-file", str(csv_path)]) == 0
    assert capsys.readouterr().out.splitlines() == ["NUT-M6: 7"]
    assert storage.load(inv_file).quantity("NUT-M6") == 7


def test_receive_file_missing_file(
    inv_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = inv_file.read_bytes()
    assert main(["--file", str(inv_file), "receive-file", str(tmp_path / "nope.csv")]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error:")
    assert captured.out == ""
    assert inv_file.read_bytes() == before
    assert storage.load(inv_file).quantity("NUT-M6") == 4


def test_receive_file_missing_columns(
    inv_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = inv_file.read_bytes()
    csv_path = _delivery(tmp_path, "sku,qty\nNUT-M6,6\n")
    assert main(["--file", str(inv_file), "receive-file", str(csv_path)]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error:")
    assert captured.out == ""
    assert inv_file.read_bytes() == before
    assert storage.load(inv_file).quantity("NUT-M6") == 4


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("NOPE,5", "line 3: unknown product: NOPE"),
        ("BOLT-M6,0", "line 3: received quantity must be positive"),
        ("BOLT-M6,x", "line 3: invalid quantity 'x'"),
    ],
)
def test_receive_file_bad_row_message(
    inv_file: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    row: str,
    message: str,
) -> None:
    before = inv_file.read_bytes()
    csv_path = _delivery(tmp_path, f"sku,quantity\nNUT-M6,6\n{row}\n")
    assert main(["--file", str(inv_file), "receive-file", str(csv_path)]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error:")
    assert message in captured.err
    assert captured.out == ""
    assert inv_file.read_bytes() == before
    assert storage.load(inv_file).quantity("NUT-M6") == 4


def test_receive_file_header_only(
    inv_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = _delivery(tmp_path, "sku,quantity\n")
    assert main(["--file", str(inv_file), "receive-file", str(csv_path)]) == 0
    assert capsys.readouterr().out == ""
    loaded = storage.load(inv_file)
    assert loaded.quantity("NUT-M6") == 4
    assert loaded.quantity("BOLT-M6") == 120
    assert loaded.quantity("DRILL-10") == 5


def test_add_command_saves_with_zero_quantity(
    inv_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--file", str(inv_file), "add", "wid-1", "Widget", "2.50"]) == 0
    assert capsys.readouterr().out == "WID-1: 0\n"
    loaded = storage.load(inv_file)
    assert loaded.quantity("WID-1") == 0
    assert loaded.get("WID-1").name == "Widget"
    assert loaded.get("WID-1").unit_price == Decimal("2.50")
    assert loaded.quantity("NUT-M6") == 4
    assert loaded.quantity("BOLT-M6") == 120
    assert loaded.quantity("DRILL-10") == 5


def test_add_command_with_quantity(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "add", "wid-1", "Widget", "2.50", "--quantity", "7"]) == 0
    assert capsys.readouterr().out == "WID-1: 7\n"
    assert storage.load(inv_file).quantity("WID-1") == 7


def test_add_zero_price_accepted(inv_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--file", str(inv_file), "add", "FREE-1", "Freebie", "0.00"]) == 0
    assert capsys.readouterr().out == "FREE-1: 0\n"
    assert storage.load(inv_file).get("FREE-1").unit_price == Decimal("0.00")


def test_add_duplicate_sku_is_an_error(
    inv_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = inv_file.read_bytes()
    assert main(["--file", str(inv_file), "add", "nut-m6", "Other", "1.00"]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error:")
    assert "already exists" in captured.err
    assert captured.out == ""
    assert inv_file.read_bytes() == before


@pytest.mark.parametrize("price", ["abc", "", "NaN", "-1.00", "1.234"])
def test_add_invalid_price_is_an_error(
    inv_file: Path, capsys: pytest.CaptureFixture[str], price: str
) -> None:
    before = inv_file.read_bytes()
    assert main(["--file", str(inv_file), "add", "WID-1", "Widget", price]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error:")
    if price == "abc":
        assert "invalid price" in captured.err
    assert captured.out == ""
    assert inv_file.read_bytes() == before


def test_add_negative_quantity_is_an_error(
    inv_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = inv_file.read_bytes()
    assert main(["--file", str(inv_file), "add", "WID-1", "Widget", "1.00", "--quantity=-1"]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("error:")
    assert captured.out == ""
    assert inv_file.read_bytes() == before


def test_add_missing_inventory_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "missing.json"
    assert main(["--file", str(path), "add", "WID-1", "Widget", "1.00"]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"error: inventory file not found: {path}\n"
    assert captured.out == ""
    assert not path.exists()
