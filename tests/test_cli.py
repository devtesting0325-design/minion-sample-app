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


def test_export_csv_command_to_file(
    inventory: Inventory, inv_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from stockroom import reports

    out = str(tmp_path / "x.csv")
    assert main(["--file", str(inv_file), "export-csv", "--out", out]) == 0
    assert capsys.readouterr().out == f"Exported 3 products to {out}\n"
    content = Path(out).read_bytes().decode("utf-8")
    assert content == reports.inventory_csv(inventory)


def test_export_csv_command_stdout(
    inventory: Inventory, inv_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from stockroom import reports

    assert main(["--file", str(inv_file), "export-csv"]) == 0
    assert capsys.readouterr().out == reports.inventory_csv(inventory)


def test_export_csv_command_utf8(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from decimal import Decimal

    from stockroom import Product

    inv = Inventory()
    inv.add_product(Product(sku="ECR", name="Écrou µ", unit_price=Decimal("0.50")), 3)
    path = tmp_path / "u.json"
    storage.save(inv, path)
    out = str(tmp_path / "u.csv")
    assert main(["--file", str(path), "export-csv", "--out", out]) == 0
    capsys.readouterr()
    text = Path(out).read_bytes().decode("utf-8")
    assert "ECR,Écrou µ,3,0.50,1.50" in text


def test_export_csv_command_empty_inventory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "empty.json"
    storage.save(Inventory(), path)
    assert main(["--file", str(path), "export-csv"]) == 0
    assert capsys.readouterr().out == "sku,name,quantity,unit_price,stock_value\n"
    out = str(tmp_path / "e.csv")
    assert main(["--file", str(path), "export-csv", "--out", out]) == 0
    assert capsys.readouterr().out == f"Exported 0 products to {out}\n"
    expected = "sku,name,quantity,unit_price,stock_value\n"
    assert Path(out).read_bytes().decode("utf-8") == expected


def test_export_csv_empty_inventory_file_is_header_only_and_unmodified(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import csv

    path = tmp_path / "empty.json"
    storage.save(Inventory(), path)
    before = path.read_bytes()
    out = tmp_path / "e.csv"
    assert main(["--file", str(path), "export-csv", "--out", str(out)]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    with out.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    assert rows == [["sku", "name", "quantity", "unit_price", "stock_value"]]
    assert path.read_bytes() == before


def test_export_csv_does_not_modify_inventory_file(
    inv_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = inv_file.read_bytes()
    assert main(["--file", str(inv_file), "export-csv"]) == 0
    assert inv_file.read_bytes() == before
    out = str(tmp_path / "x.csv")
    assert main(["--file", str(inv_file), "export-csv", "--out", out]) == 0
    assert inv_file.read_bytes() == before
    capsys.readouterr()


def test_export_csv_unwritable_out_is_an_error(
    inv_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = str(tmp_path / "missing-dir" / "x.csv")
    assert main(["--file", str(inv_file), "export-csv", "--out", out]) == 1
    assert capsys.readouterr().err.startswith("error:")


def test_export_csv_missing_output_folder_message_is_clear(
    inv_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "missing-dir"
    out = folder / "x.csv"
    assert main(["--file", str(inv_file), "export-csv", "--out", str(out)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    err = captured.err
    assert err.startswith("error:")
    assert err.count("\n") == 1
    # Names the folder that is missing and says it does not exist,
    # instead of a raw "[Errno 2] No such file or directory" message.
    assert str(folder) in err
    assert "does not exist" in err
    assert "Errno" not in err
    assert not folder.exists()
    assert not out.exists()
