"""Exercise the exchange check with both versions of the group 37 tables."""

import unittest
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
from unittest.mock import patch

from docs.n7_restrictions import exchange_check as exchange


class ExchangeGroup37Tests(unittest.TestCase):
    def test_case_table_and_receipt(self):
        read = exchange.read
        group = "5904-u8-X1-B6-9"
        for closed, receipt in product((False, True), repeat=2):
            with self.subTest(closed=closed, receipt=receipt):
                def catalogue(name):
                    rows = read(name)
                    if name == "all_complete.csv":
                        for row in rows:
                            if (row["length"], row["X"]) == ("5904", "1") and 6 <= int(row["B"]) <= 9:
                                row["status"] = "excluded" if closed else "open"
                                row["open_exceptional_shifts"] = "" if closed else "4"
                                row["completed_group"] = group if closed else ""
                    elif name == "group_results.csv":
                        rows = [r for r in rows if r["completed_group"] != group]
                        if receipt:
                            rows.append({"completed_group": group})
                    return rows

                with patch.object(exchange, "read", catalogue), redirect_stdout(StringIO()) as output:
                    if closed != receipt:
                        with self.assertRaises(AssertionError):
                            exchange.check_tables()
                    else:
                        exchange.check_tables()
                        top = 5 if closed else 8
                        self.assertIn(f"X=0 only when B <= {top}", output.getvalue())
