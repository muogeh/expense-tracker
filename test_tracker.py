import os
import tempfile
import unittest

import tracker


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.conn = tracker.connect(":memory:")

    def tearDown(self):
        self.conn.close()

    def test_to_cents(self):
        self.assertEqual(tracker.to_cents("1500.50"), 150050)
        self.assertEqual(tracker.to_cents("1,000"), 100000)

    def test_invalid_amounts(self):
        for bad in ["abc", "0", "-5", "", "nan"]:
            with self.assertRaises(ValueError):
                tracker.to_cents(bad)

    def test_invalid_date_and_month(self):
        with self.assertRaises(ValueError):
            tracker.parse_date("2026-13-40")
        with self.assertRaises(ValueError):
            tracker.parse_month("2026/12")

    def test_add_and_list(self):
        tracker.add_expense(self.conn, "5000", "transport", "Fuel", date_str="2026-12-01")
        rows = tracker.list_expenses(self.conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["category"], "Transport")
        self.assertEqual(rows[0]["amount_cents"], 500000)

    def test_empty_description_rejected(self):
        with self.assertRaises(ValueError):
            tracker.add_expense(self.conn, "100", "Office", "   ")

    def test_filters(self):
        tracker.add_expense(self.conn, "100", "Office", "Pens", date_str="2026-11-05")
        tracker.add_expense(self.conn, "200", "Fuel", "Diesel", date_str="2026-12-05")
        self.assertEqual(len(tracker.list_expenses(self.conn, month="2026-12")), 1)
        self.assertEqual(len(tracker.list_expenses(self.conn, category="office")), 1)

    def test_summary_and_total(self):
        tracker.add_expense(self.conn, "100", "Office", "Pens", date_str="2026-12-01")
        tracker.add_expense(self.conn, "300", "Office", "Paper", date_str="2026-12-02")
        tracker.add_expense(self.conn, "200", "Fuel", "Diesel", date_str="2026-12-03")
        summary = tracker.summary_by_category(self.conn, "2026-12")
        self.assertEqual(summary[0]["category"], "Office")
        self.assertEqual(summary[0]["total_cents"], 40000)
        self.assertEqual(tracker.total_spent(self.conn, "2026-12"), 60000)

    def test_delete(self):
        expense_id = tracker.add_expense(self.conn, "100", "Office", "Pens")
        self.assertTrue(tracker.delete_expense(self.conn, expense_id))
        self.assertFalse(tracker.delete_expense(self.conn, expense_id))

    def test_budget_status_flags(self):
        tracker.set_budget(self.conn, "Fuel", "1000")
        tracker.add_expense(self.conn, "850", "Fuel", "Diesel", date_str="2026-12-01")
        month, rows = tracker.budget_status(self.conn, "2026-12")
        self.assertEqual(rows[0]["flag"], "WARNING")
        tracker.add_expense(self.conn, "300", "Fuel", "Petrol", date_str="2026-12-02")
        _, rows = tracker.budget_status(self.conn, "2026-12")
        self.assertEqual(rows[0]["flag"], "OVER")
        self.assertEqual(rows[0]["remaining_cents"], -15000)

    def test_export_csv(self):
        tracker.add_expense(self.conn, "100", "Office", "Pens")
        path = os.path.join(tempfile.mkdtemp(), "out.csv")
        self.assertEqual(tracker.export_csv(self.conn, path), 1)
        with open(path, encoding="utf-8") as file:
            self.assertEqual(len(file.readlines()), 2)


if __name__ == "__main__":
    unittest.main()
