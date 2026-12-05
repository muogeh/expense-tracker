"""Business expense tracker: core logic (database, validation, reports)."""

import csv
import sqlite3
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

DB_FILE = "expenses.db"
CURRENCY = "₦"
PAYMENT_METHODS = ["Cash", "Transfer", "Card", "POS", "Cheque"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    date           TEXT    NOT NULL,
    amount_cents   INTEGER NOT NULL CHECK (amount_cents > 0),
    category       TEXT    NOT NULL,
    description    TEXT    NOT NULL,
    vendor         TEXT    NOT NULL DEFAULT '',
    payment_method TEXT    NOT NULL DEFAULT 'Cash'
);
CREATE TABLE IF NOT EXISTS budgets (
    category            TEXT PRIMARY KEY,
    monthly_limit_cents INTEGER NOT NULL CHECK (monthly_limit_cents > 0)
);
"""


# ---------- validation helpers ----------

def to_cents(value):
    """Convert a money value like '1500.50' to integer cents (150050)."""
    try:
        amount = Decimal(str(value).replace(",", "").strip())
    except InvalidOperation:
        raise ValueError(f"'{value}' is not a valid amount.")
    if not amount.is_finite() or amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def format_money(cents):
    return f"{CURRENCY}{cents / 100:,.2f}"


def parse_date(text=None):
    """Return a YYYY-MM-DD string. Defaults to today."""
    if not text:
        return date.today().isoformat()
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise ValueError(f"'{text}' is not a valid date. Use YYYY-MM-DD.")


def parse_month(text=None):
    """Return a YYYY-MM string. None means 'no month filter'."""
    if not text:
        return None
    try:
        return datetime.strptime(text.strip(), "%Y-%m").strftime("%Y-%m")
    except ValueError:
        raise ValueError(f"'{text}' is not a valid month. Use YYYY-MM.")


def clean_category(category):
    category = (category or "").strip().title()
    if not category:
        raise ValueError("Category cannot be empty.")
    return category


# ---------- database ----------

def connect(db_path=DB_FILE):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add_expense(conn, amount, category, description, date_str=None,
                vendor="", payment_method="Cash"):
    description = (description or "").strip()
    if not description:
        raise ValueError("Description cannot be empty.")
    cursor = conn.execute(
        "INSERT INTO expenses (date, amount_cents, category, description, "
        "vendor, payment_method) VALUES (?, ?, ?, ?, ?, ?)",
        (parse_date(date_str), to_cents(amount), clean_category(category),
         description, (vendor or "").strip(), (payment_method or "Cash").strip().title()),
    )
    conn.commit()
    return cursor.lastrowid


def list_expenses(conn, month=None, category=None, limit=None):
    query = "SELECT * FROM expenses WHERE 1=1"
    params = []
    month = parse_month(month)
    if month:
        query += " AND substr(date, 1, 7) = ?"
        params.append(month)
    if category:
        query += " AND category = ?"
        params.append(clean_category(category))
    query += " ORDER BY date DESC, id DESC"
    if limit:
        query += " LIMIT ?"
        params.append(int(limit))
    return conn.execute(query, params).fetchall()


def delete_expense(conn, expense_id):
    cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    return cursor.rowcount > 0


# ---------- reports ----------

def summary_by_category(conn, month=None):
    query = ("SELECT category, SUM(amount_cents) AS total_cents, COUNT(*) AS count "
             "FROM expenses")
    params = []
    month = parse_month(month)
    if month:
        query += " WHERE substr(date, 1, 7) = ?"
        params.append(month)
    query += " GROUP BY category ORDER BY total_cents DESC"
    return conn.execute(query, params).fetchall()


def total_spent(conn, month=None):
    return sum(row["total_cents"] for row in summary_by_category(conn, month))


def monthly_totals(conn):
    return conn.execute(
        "SELECT substr(date, 1, 7) AS month, SUM(amount_cents) AS total_cents, "
        "COUNT(*) AS count FROM expenses GROUP BY month ORDER BY month DESC"
    ).fetchall()


# ---------- budgets ----------

def set_budget(conn, category, amount):
    conn.execute(
        "INSERT INTO budgets (category, monthly_limit_cents) VALUES (?, ?) "
        "ON CONFLICT(category) DO UPDATE SET monthly_limit_cents = excluded.monthly_limit_cents",
        (clean_category(category), to_cents(amount)),
    )
    conn.commit()


def budget_status(conn, month=None):
    """For each budget, return spent, limit, remaining and an OK/WARNING/OVER flag."""
    month = parse_month(month) or date.today().strftime("%Y-%m")
    rows = conn.execute(
        "SELECT b.category, b.monthly_limit_cents AS limit_cents, "
        "COALESCE(SUM(e.amount_cents), 0) AS spent_cents "
        "FROM budgets b LEFT JOIN expenses e "
        "ON e.category = b.category AND substr(e.date, 1, 7) = ? "
        "GROUP BY b.category ORDER BY b.category",
        (month,),
    ).fetchall()
    result = []
    for row in rows:
        remaining = row["limit_cents"] - row["spent_cents"]
        ratio = row["spent_cents"] / row["limit_cents"]
        flag = "OVER" if ratio > 1 else "WARNING" if ratio >= 0.8 else "OK"
        result.append({
            "category": row["category"], "limit_cents": row["limit_cents"],
            "spent_cents": row["spent_cents"], "remaining_cents": remaining,
            "flag": flag,
        })
    return month, result


# ---------- export ----------

def export_csv(conn, path, month=None):
    rows = list_expenses(conn, month=month)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["ID", "Date", "Category", "Description", "Vendor",
                         "Payment Method", "Amount"])
        for row in rows:
            writer.writerow([row["id"], row["date"], row["category"],
                             row["description"], row["vendor"],
                             row["payment_method"], f"{row['amount_cents'] / 100:.2f}"])
    return len(rows)
