"""Negative controls for the mixed-family snapshot and peak replay."""
import json
import unittest
from copy import deepcopy
from unittest import mock

from docs.n7_restrictions import check_current as current
from docs.n7_restrictions.fixed_peaks import audit


class PeakReports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(audit.raw(audit.HERE / "runs.json"))
        cls.cpp = audit.sources()

    def test_archived_results(self):
        runs, totals = audit.check()
        self.assertEqual(set(runs), {"10", "11", "12", "13", "14", "15-20"})
        self.assertEqual(sum(t[1] for t in totals.values()), 195952)

    def test_missing_or_repeated_shard(self):
        for extra in ([], [self.data["parts"][0]]):
            data = deepcopy(self.data)
            data["parts"] = data["parts"][:-1] + extra
            with self.assertRaises(AssertionError):
                audit.verify(data, self.cpp)

    def test_wrong_join_count_or_candidate(self):
        for line, old, new in ((3, "29233", "29232"), (5, "12467 ", "12468 "),
                               (5, "12467 0", "12467 1"), (-1, "0/4", "1/4")):
            data = deepcopy(self.data)
            output = data["parts"][0]["stdout"]
            if old not in output[line]:
                self.fail((line, old, output[line]))
            output[line] = output[line].replace(old, new)
            with self.assertRaises(AssertionError):
                audit.verify(data, self.cpp)

    def test_wrong_source(self):
        with self.assertRaises(AssertionError):
            audit.verify(self.data, {**self.cpp, 10: self.cpp[11]})


class CurrentOptions(unittest.TestCase):
    def test_direct_exclusions_require_negative_results(self):
        from unittest.mock import patch

        rows = current.short.read_runs()
        # Alter just one reading, leaving the coverage of the target intact.
        row = next(r for r in rows if r["run"] == "13_6_1_r0_a" and r["main_rows"] == "83")
        for forests, leads in (("1", "1"), ("1", "0"), ("0", "1")):
            with self.subTest(forests=forests, leads=leads), patch.object(current.short, "read_runs", return_value=rows):
                row.update(mains_with_forest=forests, leads=leads)
                with self.assertRaisesRegex(AssertionError, "direct exclusion"):
                    current.short.check_profiles(verbose=False)

    def test_minimum_peaks(self):
        self.assertEqual(list(current.minimum_peaks()), [
            (75, 9, 9, list(range(6, 70, 3)), [6, 6]),
            (84, 9, 9, list(range(6, 79, 3)), [6, 6]),
            (85, 9, 8, list(range(6, 82, 3)), [6, 5]),
            (86, 8, 8, list(range(4, 83, 3)), [6, 6]),
        ])

    def test_second_run_requires_all_five_targets(self):
        direct = {(13, 10, 0, r, 84-r) for r in (82, 83, 84)}
        nested = {(14, 11, 0, r, 83-r) for r in (82, 83)}
        # The earlier targets are immaterial to this completeness check.
        earlier = set(range(37)), set(range(37, 43))
        current.check_short_targets(*earlier)
        current.check_short_targets(earlier[0] | direct, earlier[1] | nested)
        for target in direct | nested:
            with self.subTest(target=target), self.assertRaises(AssertionError):
                current.check_short_targets(earlier[0] | (direct - {target}),
                                            earlier[1] | (nested - {target}))

    def test_queue_requires_all_nineteen_targets(self):
        direct, nested = current.QUEUE_DIRECT, current.QUEUE_NESTED
        self.assertEqual((len(direct), len(nested)), (8, 11))
        # The queue comes after the second 13-row run.
        earlier = (set(range(37)) | current.SECOND_DIRECT,
                   set(range(37, 43)) | current.SECOND_NESTED)
        current.check_short_targets(earlier[0] | direct, earlier[1] | nested)
        for target in direct | nested:
            with self.subTest(target=target), self.assertRaises(AssertionError):
                current.check_short_targets(earlier[0] | (direct - {target}),
                                            earlier[1] | (nested - {target}))

    def test_last_search_requires_all_eight_targets(self):
        direct, nested = current.LAST_DIRECT, current.LAST_NESTED
        self.assertEqual((len(direct), len(nested)), (3, 5))
        # It comes after the second 13-row run and the other four searches.
        earlier = (set(range(37)) | current.SECOND_DIRECT | current.QUEUE_DIRECT,
                   set(range(37, 43)) | current.SECOND_NESTED | current.QUEUE_NESTED)
        current.check_short_targets(earlier[0] | direct, earlier[1] | nested)
        for target in direct | nested:
            with self.subTest(target=target), self.assertRaises(AssertionError):
                current.check_short_targets(earlier[0] | (direct - {target}),
                                            earlier[1] | (nested - {target}))

    def test_reported_lead_excludes_nothing(self):
        # A searched target does not exclude its option if a row reports a
        # lead there. The 92-row target of the last search is the only
        # option of profile (92, 10).
        options = current.read_options()
        rows = current.short.read_runs()
        for i, row in enumerate(rows):
            spoiled = rows[:i] + [dict(row, leads="1")] + rows[i+1:]
            with mock.patch.object(current.short, "read_runs", return_value=spoiled), \
                    self.assertRaisesRegex(AssertionError, "reports a lead",
                                           msg=(row["run"], row["main_rows"])):
                current.short_options(options)
        last = [dict(row, leads="1") if (row["run"], row["main_rows"]) == ("4_0_1_r0_b", "92")
                else row for row in rows]
        if last != rows:
            with mock.patch.object(current.short, "read_runs", return_value=last), \
                    self.assertRaisesRegex(AssertionError, "reports a lead"):
                current.reconcile()

    def test_one_row_search_requires_all_ten_targets(self):
        direct, nested = current.ONE_ROW_DIRECT, current.ONE_ROW_NESTED
        self.assertEqual((len(direct), len(nested)), (3, 7))
        # It comes after every search of the queue.
        earlier = (set(range(37)) | current.SECOND_DIRECT | current.QUEUE_DIRECT | current.LAST_DIRECT,
                   set(range(37, 43)) | current.SECOND_NESTED | current.QUEUE_NESTED | current.LAST_NESTED)
        current.check_short_targets(earlier[0] | direct, earlier[1] | nested)
        for target in direct | nested:
            with self.subTest(target=target), self.assertRaises(AssertionError):
                current.check_short_targets(earlier[0] | (direct - {target}),
                                            earlier[1] | (nested - {target}))

    def test_distinct_evidence_and_exchange_partners(self):
        rows, fixed, peaks, remaining, reported = current.reconcile()
        self.assertEqual(set(rows), fixed | peaks | remaining)
        runs = {row["run"] for row in current.short.read_runs()}
        second, queue, last = "13_10_0_r0_b" in runs, "4_0_1_r0" in runs, "4_0_1_r0_b" in runs
        one_row = "1_1_0_r0" in runs
        self.assertEqual(current.size(remaining), (666, 154) if one_row else (676, 157) if last
                         else (684, 160) if queue else (703, 164) if second else (708, 166))
        self.assertEqual(current.size(remaining - reported.keys()), (314, 105) if one_row else (324, 108) if last
                         else (332, 111) if queue else (351, 120) if second else (356, 122))
        self.assertTrue(all(o.x == o.y == 0 for o in reported))
        self.assertEqual({(o.r, o.G, o.t, o.B) for o in remaining
                          if o.x == o.y == 0 and o.four_on_main() in remaining},
                         {(76, 2, 21, 0), (85, 2, 10, 2), (85, 2, 12, 0),
                          (86, 1, 10, 1), (87, 0, 10, 0)})
        self.assertFalse(any(o.x and o.B > 2 for o in remaining))
