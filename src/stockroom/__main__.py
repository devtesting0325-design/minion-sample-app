"""Command line: python -m stockroom --file inventory.json <command> ..."""

import argparse
import sys
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from pathlib import Path

from stockroom import delivery, reports, storage
from stockroom.errors import DeliveryFileError, StockroomError
from stockroom.models import Product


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

    search = sub.add_parser("search", help="list products whose name contains the text")
    search.add_argument("text")

    for name in ("receive", "ship"):
        cmd = sub.add_parser(name, help=f"{name} stock for a product")
        cmd.add_argument("sku")
        cmd.add_argument("quantity", type=int)

    rf = sub.add_parser(
        "receive-file", help="receive a delivery from a CSV file with columns sku,quantity"
    )
    rf.add_argument("path", type=Path)

    add = sub.add_parser("add", help="add a new product")
    add.add_argument("sku")
    add.add_argument("name")
    add.add_argument("price", help="unit price, e.g. 2.50")
    add.add_argument("--quantity", type=int, default=0, help="initial quantity (default 0)")
    return parser


def _parse_price(text: str) -> Decimal:
    try:
        price = Decimal(text.strip())
    except InvalidOperation:
        raise ValueError(f"invalid price: {text!r}") from None
    if not price.is_finite():
        raise ValueError(f"invalid price: {text!r}")
    return price


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "add" and not args.file.exists():
            raise StockroomError(f"inventory file not found: {args.file}")
        inventory = storage.load(args.file)
        if args.command == "low-stock":
            print(reports.format_low_stock(reports.low_stock(inventory, args.threshold)))
        elif args.command == "value":
            if args.by_product:
                print(reports.format_value_by_product(reports.value_by_product(inventory)))
            else:
                print(f"{inventory.total_value():.2f}")
        elif args.command == "search":
            print(reports.format_search(reports.search_products(inventory, args.text)))
        elif args.command == "receive-file":
            received: dict[str, int] = {}
            for row in delivery.read_delivery(args.path):
                try:
                    received[row.sku.upper()] = inventory.receive(row.sku, row.quantity)
                except (StockroomError, ValueError) as exc:
                    raise DeliveryFileError(f"line {row.line}: {exc}") from exc
            storage.save(inventory, args.file)
            for sku, new_qty in received.items():
                print(f"{sku}: {new_qty}")
        elif args.command == "add":
            product = Product(sku=args.sku, name=args.name, unit_price=_parse_price(args.price))
            inventory.add_product(product, args.quantity)
            storage.save(inventory, args.file)
            print(f"{product.sku}: {args.quantity}")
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
