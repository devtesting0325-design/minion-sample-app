"""Command line: python -m stockroom --file inventory.json <command> ..."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from stockroom import reports, storage
from stockroom.errors import StockroomError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stockroom")
    parser.add_argument("--file", type=Path, required=True, help="inventory JSON file")
    sub = parser.add_subparsers(dest="command", required=True)

    low = sub.add_parser(
        "low-stock",
        help="list products at or below their reorder level (or --threshold if they have none)",
    )
    low.add_argument(
        "--threshold",
        type=int,
        default=reports.DEFAULT_LOW_STOCK_THRESHOLD,
        help="threshold for products without their own reorder level",
    )

    sub.add_parser("value", help="print the total stock value")

    for name in ("receive", "ship"):
        cmd = sub.add_parser(name, help=f"{name} stock for a product")
        cmd.add_argument("sku")
        cmd.add_argument("quantity", type=int)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        inventory = storage.load(args.file)
        if args.command == "low-stock":
            print(reports.format_low_stock(reports.low_stock(inventory, args.threshold)))
        elif args.command == "value":
            print(f"{inventory.total_value():.2f}")
        else:
            new_qty = getattr(inventory, args.command)(args.sku, args.quantity)
            storage.save(inventory, args.file)
            print(f"{args.sku.upper()}: {new_qty}")
    except (StockroomError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
