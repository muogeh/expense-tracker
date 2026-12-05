"""Business expense tracker: command-line interface."""

import argparse
import sys

import tracker


def print_table(headers, rows):
    if not rows:
        return
    widths = [max(len(str(h)), *(len(str(r[i])) for r in rows)) for i, h in enumerate(headers)]
    line = "  ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers))
    print(line)
    print("-" * len(line))
    for row in rows:
        print("  ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row)))


def cmd_add(conn, args):
    expense_id = tracker.add_expense(
        conn, args.amount, args.category, args.description,
        date_str=args.date, vendor=args.vendor, payment_method=args.method,
    )
    print(f"Added expense #{expense_id}: {tracker.format_money(tracker.to_cents(args.amount))} "
          f"({tracker.clean_category(args.category)})")


def cmd_list(conn, args):
    rows = tracker.list_expenses(conn, month=args.month, category=args.category, limit=args.limit)
    if not rows:
        print("No expenses found.")
        return
    table = [(r["id"], r["date"], r["category"], r["description"], r["vendor"],
              r["payment_method"], tracker.format_money(r["amount_cents"])) for r in rows]
    print_table(["ID", "Date", "Category", "Description", "Vendor", "Method", "Amount"], table)
    print(f"\n{len(rows)} expense(s), total {tracker.format_money(sum(r['amount_cents'] for r in rows))}")


def cmd_summary(conn, args):
    rows = tracker.summary_by_category(conn, month=args.month)
    if not rows:
        print("No expenses found.")
        return
    total = sum(r["total_cents"] for r in rows)
    table = [(r["category"], r["count"], tracker.format_money(r["total_cents"]),
              f"{r['total_cents'] / total * 100:.1f}%") for r in rows]
    print(f"Summary for {args.month or 'all time'}")
    print_table(["Category", "Count", "Total", "Share"], table)
    print(f"\nTotal spent: {tracker.format_money(total)}")


def cmd_monthly(conn, args):
    rows = tracker.monthly_totals(conn)
    if not rows:
        print("No expenses found.")
        return
    table = [(r["month"], r["count"], tracker.format_money(r["total_cents"])) for r in rows]
    print_table(["Month", "Count", "Total"], table)


def cmd_delete(conn, args):
    if tracker.delete_expense(conn, args.id):
        print(f"Deleted expense #{args.id}.")
    else:
        print(f"No expense with ID {args.id}.")


def cmd_budget_set(conn, args):
    tracker.set_budget(conn, args.category, args.amount)
    print(f"Monthly budget for {tracker.clean_category(args.category)} set to "
          f"{tracker.format_money(tracker.to_cents(args.amount))}.")


def cmd_budget_status(conn, args):
    month, rows = tracker.budget_status(conn, month=args.month)
    if not rows:
        print("No budgets set. Use: python3 main.py budget-set <category> <amount>")
        return
    table = [(r["category"], tracker.format_money(r["limit_cents"]),
              tracker.format_money(r["spent_cents"]),
              tracker.format_money(r["remaining_cents"]), r["flag"]) for r in rows]
    print(f"Budget status for {month}")
    print_table(["Category", "Limit", "Spent", "Remaining", "Status"], table)


def cmd_export(conn, args):
    count = tracker.export_csv(conn, args.file, month=args.month)
    print(f"Exported {count} expense(s) to {args.file}")


def build_parser():
    parser = argparse.ArgumentParser(description="Business expense tracker")
    parser.add_argument("--db", default=tracker.DB_FILE, help="database file (default: expenses.db)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="record an expense")
    p.add_argument("amount")
    p.add_argument("category")
    p.add_argument("description")
    p.add_argument("--date", help="YYYY-MM-DD (default: today)")
    p.add_argument("--vendor", default="")
    p.add_argument("--method", default="Cash", help="Cash, Transfer, Card, POS, Cheque")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="list expenses")
    p.add_argument("--month", help="YYYY-MM")
    p.add_argument("--category")
    p.add_argument("--limit", type=int)
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("summary", help="totals by category")
    p.add_argument("--month", help="YYYY-MM")
    p.set_defaults(func=cmd_summary)

    p = sub.add_parser("monthly", help="totals by month")
    p.set_defaults(func=cmd_monthly)

    p = sub.add_parser("delete", help="delete an expense by ID")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_delete)

    p = sub.add_parser("budget-set", help="set a monthly budget for a category")
    p.add_argument("category")
    p.add_argument("amount")
    p.set_defaults(func=cmd_budget_set)

    p = sub.add_parser("budget-status", help="compare spending with budgets")
    p.add_argument("--month", help="YYYY-MM (default: this month)")
    p.set_defaults(func=cmd_budget_status)

    p = sub.add_parser("export", help="export expenses to CSV")
    p.add_argument("file", nargs="?", default="expenses.csv")
    p.add_argument("--month", help="YYYY-MM")
    p.set_defaults(func=cmd_export)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    conn = tracker.connect(args.db)
    try:
        args.func(conn, args)
    except ValueError as error:
        print(f"Error: {error}")
        return 1
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
