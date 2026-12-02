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

    low = sub.add_parser("low-stock", help="list products at or below a threshold")
    low.add_argument("--threshold", type=int, default=reports.DEFAULT_LOW_STOCK_THRESHOLD)

    val = sub.add_parser("value", help="print the total stock value")
    val.add_argument(
        "--by-product",
        action="store_true",
        help="list each product's stock value, highest first, then the total",
    )

    exp = sub.add_parser("export-csv", help="export the whole inventory as CSV")
    exp.add_argument(
        "--out",
        type=Path,
        default=None,
        help="write the CSV to this file instead of standard output",
    )

    for command_name in ("receive", "ship"):
        stock_parser = sub.add_parser(command_name, help=f"{command_name} stock for a product")
        stock_parser.add_argument("sku")
        stock_parser.add_argument("quantity", type=int)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        inventory = storage.load(args.file)
        if args.command == "low-stock":
            print(reports.format_low_stock(reports.low_stock(inventory, args.threshold)))
        elif args.command == "value":
            if args.by_product:
                print(reports.format_value_by_product(reports.value_by_product(inventory)))
            else:
                print(f"{inventory.total_value():.2f}")
        elif args.command == "export-csv":
            text = reports.inventory_csv(inventory)
            if args.out is None:
                sys.stdout.write(text)
            else:
                out_dir = args.out.parent
                if not out_dir.is_dir():
                    raise ValueError(f"output folder does not exist: {out_dir}")
                with args.out.open("w", encoding="utf-8", newline="") as out_file:
                    out_file.write(text)
                print(f"Exported {len(inventory.products())} products to {args.out}")
        else:
            new_qty = getattr(inventory, args.command)(args.sku, args.quantity)
            storage.save(inventory, args.file)
            print(f"{args.sku.upper()}: {new_qty}")
    except (StockroomError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
