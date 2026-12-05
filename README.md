# Business Expense Tracker

A Python command-line tool for recording and analysing business expenses. It stores data in SQLite, validates all input, tracks monthly budgets per category and exports reports to CSV. It uses the Python standard library only.

## Features
- Record expenses with date, category, description, vendor and payment method
- Filter and list expenses by month or category
- Summary report by category, with totals and percentage share
- Monthly totals report
- Monthly budgets per category with OK / WARNING / OVER status
- Export to CSV
- Money stored as integer cents to avoid rounding errors
- Input validation for amounts, dates and months
- Unit tests

## Requirements
Python 3.8 or newer. No packages to install.

## Usage
```bash
python3 main.py add 5000 Transport "Fuel for delivery van" --vendor Total --date 2026-12-01
python3 main.py add 12500.50 Office "Printer paper" --method Transfer
python3 main.py list --month 2026-12
python3 main.py summary --month 2026-12
python3 main.py monthly
python3 main.py budget-set Transport 20000
python3 main.py budget-status --month 2026-12
python3 main.py export report.csv --month 2026-12
python3 main.py delete 2
```

Use `--db other.db` before the command to keep a separate database, for example `python3 main.py --db shop.db list`.

## Example output
```
Summary for 2026-12
Category   Count  Total       Share
-----------------------------------
Office     1      ₦12,500.50  71.4%
Transport  1      ₦5,000.00   28.6%

Total spent: ₦17,500.50
```

## Run the tests
```bash
python3 -m unittest -v
```

## Project structure
- `tracker.py`: database, validation and report logic
- `main.py`: command-line interface
- `test_tracker.py`: unit tests

## Skills practised
SQLite and SQL queries, argparse command-line design, input validation, decimal money handling, CSV export, unit testing, separating logic from interface

## Roadmap
- Receipts and attachments
- Recurring expenses
- Charts and monthly PDF reports
