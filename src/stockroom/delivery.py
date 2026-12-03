"""Reading delivery CSV files (columns: sku, quantity)."""

import csv
from pathlib import Path
from typing import NamedTuple

from stockroom.errors import DeliveryFileError


class DeliveryRow(NamedTuple):
    line: int
    sku: str
    quantity: int


def read_delivery(path: Path) -> list[DeliveryRow]:
    """Parse a delivery CSV into rows, in file order."""
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            fieldnames = reader.fieldnames
            raw_rows = [(reader.line_num, row) for row in reader]
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise DeliveryFileError(f"cannot read delivery file: {path}") from exc

    if fieldnames is None:
        raise DeliveryFileError("delivery file must have the columns sku and quantity")
    names = {name.strip(): name for name in fieldnames if name is not None}
    if "sku" not in names or "quantity" not in names:
        raise DeliveryFileError("delivery file must have the columns sku and quantity")

    rows: list[DeliveryRow] = []
    for line, raw in raw_rows:
        sku_text = raw.get(names["sku"]) or ""
        qty_text = raw.get(names["quantity"]) or ""
        if not sku_text.strip() and not qty_text.strip():
            continue
        sku = sku_text.strip()
        if not sku:
            raise DeliveryFileError(f"line {line}: missing sku")
        try:
            quantity = int(qty_text.strip())
        except ValueError as exc:
            raise DeliveryFileError(f"line {line}: invalid quantity {qty_text!r}") from exc
        rows.append(DeliveryRow(line, sku, quantity))
    return rows
