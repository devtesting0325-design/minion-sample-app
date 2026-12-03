from pathlib import Path

import pytest


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "delivery.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_read_delivery_parses_rows(tmp_path: Path) -> None:
    from stockroom.delivery import read_delivery

    path = _write(tmp_path, "sku,quantity,note\n BOLT-M6 , 10 ,x\nnut-m6,3,y\n")
    rows = read_delivery(path)
    assert rows == [(2, "BOLT-M6", 10), (3, "nut-m6", 3)]
    assert [(r.line, r.sku, r.quantity) for r in rows] == [(2, "BOLT-M6", 10), (3, "nut-m6", 3)]


def test_read_delivery_missing_file(tmp_path: Path) -> None:
    from stockroom.delivery import read_delivery
    from stockroom.errors import DeliveryFileError

    with pytest.raises(DeliveryFileError, match="cannot read"):
        read_delivery(tmp_path / "nope.csv")


@pytest.mark.parametrize("text", ["sku,qty\nBOLT-M6,1\n", ""])
def test_read_delivery_missing_columns(tmp_path: Path, text: str) -> None:
    from stockroom.delivery import read_delivery
    from stockroom.errors import DeliveryFileError

    with pytest.raises(DeliveryFileError, match="columns sku and quantity"):
        read_delivery(_write(tmp_path, text))


@pytest.mark.parametrize("value", ["abc", ""])
def test_read_delivery_bad_quantity(tmp_path: Path, value: str) -> None:
    from stockroom.delivery import read_delivery
    from stockroom.errors import DeliveryFileError

    path = _write(tmp_path, f"sku,quantity\nBOLT-M6,{value}\n")
    with pytest.raises(DeliveryFileError, match="line 2") as excinfo:
        read_delivery(path)
    assert "invalid quantity" in str(excinfo.value)


def test_read_delivery_missing_sku(tmp_path: Path) -> None:
    from stockroom.delivery import read_delivery
    from stockroom.errors import DeliveryFileError

    path = _write(tmp_path, "sku,quantity\n ,5\n")
    with pytest.raises(DeliveryFileError, match="line 2: missing sku"):
        read_delivery(path)
