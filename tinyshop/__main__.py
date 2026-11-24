"""Order listing, regression evidence and local preview command line."""

import argparse
import json

from .orders import page_orders, regression_report
from .web import serve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    orders = commands.add_parser("orders")
    orders.add_argument("--page", type=int, default=1)
    orders.add_argument("--per-page", type=int, default=15)
    commands.add_parser("regression")
    web = commands.add_parser("serve")
    web.add_argument("--port", type=int, default=8886)
    args = parser.parse_args()
    try:
        if args.command == "serve":
            serve(args.port)
        else:
            data = page_orders(args.page, args.per_page) if args.command == "orders" else regression_report()
            print(json.dumps(data, indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
