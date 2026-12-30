"""Recount the fixed comparisons and check the recorded survivors without Modal."""

from pathlib import Path
import json
import subprocess
import sys
import unittest


class MapElitesEvidence(unittest.TestCase):
    def test_mixed_first_round(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        data = json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(root / "resistant" / "recount.py"),
                    "--mixed",
                    "--first-round",
                ],
                cwd=root,
                timeout=300,
            )
        )
        self.assertEqual(data["reference"], 1143)
        self.assertEqual(data["native"], {"dead": 521})
        self.assertEqual(data["independent"], {"dead": 20})
        self.assertEqual((data["labels"], data["orders"], data["spellings"]), (6167, 621, 1962))
        for method, trials, fresh in [
            ("broad", 19, 2),
            ("mixed", 19, 2),
            ("recent", 19, 1),
            ("all", 57, 3),
        ]:
            row = data["methods"][method]
            self.assertEqual((row["trials"], row["edits"]), (trials, 240000 * trials))
            self.assertEqual(row["probe"], {"both_exits": fresh})
            self.assertEqual(row["repeating_trials"], 0)
        self.assertEqual(data["methods"]["all"]["occurrences"], 21381)
        self.assertEqual(
            data["paired"]["broad-mixed"],
            dict(wins=1, ties=17, losses=1, shared=1, left_only=1, right_only=1),
        )
        self.assertEqual(data["matched"]["none_to_one"]["pairs"], 12)

    def test_resistant_starters(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        report = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "resistant" / "recount.py")],
                cwd=root,
                timeout=300,
            )
        )
        self.assertEqual(report["reference"], 1136)
        self.assertEqual(report["native"], {"dead": 196})
        self.assertEqual(report["independent"], {"dead": 24})
        self.assertEqual(
            (report["labels"], report["spellings"], report["orders"]), (1093, 289, 203)
        )
        combined = report["methods"]["all"]
        self.assertEqual((combined["edits"], combined["occurrences"]), (273600000, 95338))
        self.assertEqual(combined["cumulative"], [5, 6, 7, 7])
        self.assertEqual((combined["fresh"], report["outside_only"]), (7, 7))
        self.assertEqual(combined["probe"], {"both_exits": 7})
        for method, keys, fresh, sets, trials in [
            ("random", 191, 5, 380, 12),
            ("unique", 188, 4, 379, 4),
            ("spread", 181, 4, 10, 9),
        ]:
            row = report["methods"][method]
            self.assertEqual((row["trials"], row["edits"]), (380, 91200000))
            self.assertEqual(
                (row["keys"], row["fresh"], row["starting_sets"], row["fresh_trials"]),
                (keys, fresh, sets, trials),
            )
            self.assertEqual(row["repeating_trials"], 377 if method == "random" else 0)
            self.assertEqual(row["probe"], {"both_exits": fresh})
        self.assertEqual(
            report["paired"]["unique-spread"],
            dict(wins=4, losses=9, ties=367, shared=3, left_only=1, right_only=1),
        )

    def test_starting_pools(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        report = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "starts" / "recount.py")],
                cwd=root,
                timeout=240,
            )
        )
        self.assertEqual(report["exact"], {"dead": 6553})
        self.assertEqual(report["excluded_start_or_archive_keys"], 926)
        data = report["summary"]
        self.assertEqual(data["all"]["attempts"], 34_560_000)
        self.assertEqual(data["all"]["graphs"], 545)
        self.assertEqual(data["all"]["absent_from_archive"], 214)
        self.assertEqual(data["all"]["fresh"], 210)
        self.assertEqual(data["all"]["outside_only"], 189)
        for pool, random_count, spread_count in [
            ("original", 1, 0),
            ("long", 12, 20),
            ("survivor", 168, 182),
        ]:
            random, spread = data[pool + "-random"], data[pool + "-spread"]
            self.assertEqual((random["trials"], spread["trials"]), (24, 24))
            self.assertEqual((random["fresh"], spread["fresh"]), (random_count, spread_count))
            self.assertEqual(spread["repeated_starts"], 0)
            self.assertGreater(spread["median_min_distance"], random["median_min_distance"])
        self.assertEqual(
            report["paired"]["survivor"],
            dict(common=151, random=6, random_only=17, spread=18, spread_only=31),
        )

    def test_matched_parent_selection(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        report = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "novelty.py")], cwd=root, timeout=120
            )
        )
        self.assertEqual(report["paired_graph_counts"], dict(more=8, less=12, tie=28))
        self.assertEqual(report["overlap"], dict(common=29, control_only=20, discounted_only=6))
        self.assertEqual(report["exact"], {"dead": 124})
        self.assertEqual(
            report["union"],
            dict(
                spellings=84, orders=57, graphs=55, new_orders=0, new_graphs=0, undecided_graphs=12
            ),
        )
        for arm, changed, orders, graphs in [("3", 0, 51, 49), ("4", 29362, 37, 35)]:
            row = report["arms"][arm]
            self.assertEqual(
                (row["trials"], row["attempts"], row["successful"]), (48, 11520000, 27)
            )
            self.assertEqual(
                (row["changed"], row["orders"], row["graphs"]), (changed, orders, graphs)
            )
            self.assertEqual(row["graphs_per_cpu_hour"], round(3600 * graphs / row["cpu"], 1))

    def test_whole_loop_problems(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        data = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "graphs.py")], cwd=root, timeout=120
            )
        )
        self.assertEqual(
            data,
            dict(
                occurrences=241_632,
                spellings=613,
                orders=393,
                graphs=372,
                shared_graphs=19,
                split_orders=0,
                pilot_graphs=45,
                rediscovered=45,
                additional=327,
            ),
        )

    def test_full_archive(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        data = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "followup.py")], cwd=root, timeout=120
            )
        )
        self.assertEqual(
            data["totals"],
            dict(
                inputs=40,
                attempts=194_922_222_870,
                trials=192_494,
                passed=241_632,
                labelled=6318,
                spellings=613,
                outside_spellings=538,
                orders=393,
                outside_orders=318,
                mixed_orders=0,
                dead_spellings=613,
                capped_replays=0,
                singleton_orders=58,
                top_ten_occurrences=131_975,
            ),
        )
        self.assertEqual(
            data["prefix_orders"], {"1": 188, "5": 259, "10": 297, "20": 346, "30": 375, "40": 393}
        )
        self.assertEqual(data["paired"]["0"], dict(crossover_only=8100, both=1418, neither=4))
        self.assertEqual(
            data["paired"]["1"],
            dict(crossover_only=22941, other_only=808, both=12804, neither=1519),
        )
        self.assertEqual(
            [(r["successful"], r["orders"]) for r in data["matched"].values()],
            [
                (1393, 75),
                (18, 16),
                (11, 13),
                (9518, 135),
                (11538, 226),
                (4481, 116),
                (2681, 88),
                (35745, 327),
            ],
        )

    def test_saved_runs(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        data = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "replay.py")], cwd=root, timeout=120
            )
        )
        self.assertEqual(sum(x["attempts"] for x in data["local"].values()), 1_200_000)
        self.assertEqual([row["survived"] for row in data["local"].values()], [0, 0, 0, 1, 1, 0])
        self.assertEqual([row["runs"] for row in data["pilot"].values()], [13] * 4 + [51] * 4)
        self.assertEqual(
            [row["survived"] for row in data["pilot"].values()], [0, 0, 0, 40, 15, 6, 0, 68]
        )
        self.assertEqual(
            [(r["orders"], r["outside_orders"]) for r in data["pilot"].values()],
            [(0, 0)] * 3 + [(15, 9), (9, 6), (5, 3), (0, 0), (33, 23)],
        )

    def test_two_spellings_of_one_path(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        code = """
import sys
sys.path.insert(0, sys.argv[1])
from replay import canonical, diversity, mirror, order_key
a = "66646664664666466644666466466646664[312]5[213]466646666"
b = "66646664664666466644666466466646664[312]6[132]366646666"
assert canonical(a) != canonical(b)
assert order_key(a) == order_key(b) == order_key(mirror(b))
assert diversity([a, b, mirror(a), a]) == dict(
    spellings=2, outside_spellings=2, orders=1, outside_orders=1, mixed_orders=0
)
"""
        subprocess.run([sys.executable, "-I", "-B", "-c", code, str(root)], check=True, timeout=30)


if __name__ == "__main__":
    unittest.main()
