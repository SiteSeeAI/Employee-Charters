"""Run beside finance_v001_tests.py. A nonzero result flags a design gap."""
import sqlite3
from finance_v001_tests import SCHEMA, clearance, posting


def main():
    # Synthetic data. The bank credit is real within the fixture, but the
    # Founder has issued no disposition allocating it to either work order.
    with sqlite3.connect(":memory:") as database:
        database.executescript(SCHEMA)
        database.execute("INSERT INTO invoices VALUES ('I', 'Group', 300000)")
        database.executemany(
            "INSERT INTO scoped_orders VALUES ('I', ?, 1)",
            [("Harbor",), ("Cedar",)],
        )
        posting(database, "test-bank", "receipt", "Group", 150000, {"I": 150000})
        cleared_orders = sorted(clearance(database, "I"))

    print("One USD 3,000 invoice, USD 1,500 observed bank credit, two accepted scopes.")
    print("Founder allocation decisions supplied: 0")
    print("Expected released work orders: []")
    print(f"Observed released work orders: {cleared_orders}")
    print("Result:", "GAP" if cleared_orders else "PASS")
    return int(bool(cleared_orders))


if __name__ == "__main__":
    raise SystemExit(main())
