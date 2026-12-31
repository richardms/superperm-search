"""Recount the fixed comparisons and check the recorded survivors without Modal."""

from pathlib import Path
import json
import subprocess
import sys
import unittest


class MapElitesEvidence(unittest.TestCase):
    def paired_report(self, name, *options):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        cmd = [
            sys.executable,
            "-I",
            "-B",
            str(root / "paired" / name),
            ".",
            "--mode",
            "replay",
            *options,
        ]
        return json.loads(subprocess.check_output(cmd, cwd=root, timeout=600))

    def test_isolated_moves(self):
        data = self.paired_report("walk_check.py", "--phase", "isolated")
        self.assertTrue(data["complete"])
        self.assertEqual(data["layers"], [[548, 548]])
        self.assertEqual(data["counts"], [0, 0, 119082369, 130143198, 39])
        self.assertEqual(data["new"], 0)
        self.assertEqual(data["spellings"], 0)
        self.assertEqual(data["keys"], 0)
        self.assertEqual(data["fresh"], 0)
        self.assertEqual(data["native"], {})
        self.assertEqual(data["independent"], {})
        self.assertEqual(data["probe"], {})

    def test_last_moves(self):
        data = self.paired_report("walk_check.py", "--phase", "reserve")
        self.assertTrue(data["complete"])
        self.assertEqual(data["layers"], [[16, 16]])
        self.assertEqual(data["counts"], [1374, 69371, 2576348, 2606220, 92])
        self.assertEqual((data["new"], data["fresh"]), (0, 0))

    def test_separate_routes(self):
        data = self.paired_report("reserve.py")
        self.assertEqual(
            data["counts"],
            dict(
                singles=37632,
                pairs=1244258,
                unique=1237666,
                single_hits=19,
                pair_hits=63,
                labels=59,
                keys=31,
                fresh=3,
                single_fresh=1,
                pair_fresh=2,
            ),
        )
        self.assertEqual(data["native"], {"dead": 31})
        self.assertEqual(data["independent"], {"dead": 7})
        self.assertEqual(data["probe"], {"both_exits": 3})
        for phase, parents, n, k, possible in [
            ("early", 548, 1216332, 304288, 0),
            ("both", 6, 21334, 5335, 2),
        ]:
            stats = data[phase]["stats"]
            self.assertEqual(
                (stats["parents"], stats["candidates"], stats["selected"]), (parents, n, k)
            )
            self.assertEqual((stats["possible"], stats["resistant"]), (possible, 0))
        for name, seen, fresh in [
            ("random", 219, 12),
            ("least", 480, 32),
            ("least_positive", 601, 32),
        ]:
            self.assertEqual(sum(data["early"]["arms"][name]["survived"]), seen)
            self.assertEqual(sum(data["both"]["arms"][name]["fresh"]), fresh)
        for name in ("one", "two"):
            self.assertEqual(data["both"]["arms"][name]["ever"], 0)

    def test_trace_ranking(self):
        data = self.paired_report("trace_check.py")
        stats = data["stats"]
        self.assertEqual((stats["total"], stats["passed"]), (453642, 65068))
        self.assertEqual((stats["parents"], stats["nonempty"], stats["sources"]), (474, 470, 18))
        self.assertEqual((stats["candidates"], stats["selected"]), (342195, 85726))
        self.assertEqual((stats["possible"], stats["resistant"], stats["recomputed"]), (14, 1, 481))
        for name, survived, fresh, ever, escapes in [
            ("random", 192486, 136, 14, 3),
            ("one", 70391, 21, 2, 0),
            ("two", 48254, 0, 0, 0),
            ("least_positive", 302779, 191, 12, 16),
            ("least", 312282, 160, 10, 16),
        ]:
            row = data["arms"][name]
            self.assertEqual(len(row["fresh"]), 16)
            self.assertEqual(sum(row["survived"]), survived)
            self.assertEqual((sum(row["fresh"]), row["ever"]), (fresh, ever))
            self.assertEqual(sum(row["escapes"]), escapes)

    def test_repeated_moves(self):
        data = self.paired_report("walk_check.py")
        self.assertTrue(data["complete"])
        self.assertEqual(data["layers"], [[3678, 3688], [3688, 3688]])
        self.assertEqual(data["counts"], [287361, 3644159, 1080680158, 1139613294, 1257815])
        self.assertEqual([data[k] for k in ("new", "spellings", "keys", "fresh")], [10, 5, 4, 3])
        self.assertEqual(data["native"], {"dead": 4})
        self.assertEqual(data["independent"], {"dead": 3})
        self.assertEqual(data["probe"], {"both_exits": 2, "combined": 1})

    def test_turns(self):
        data = self.paired_report("bend_check.py")
        self.assertEqual(data["pivot"]["counts"], [96946332, 3226, 1920, 1134, 1134])
        self.assertEqual(data["reverse"]["counts"], [102397698, 91323, 84669, 78816, 2673])
        self.assertEqual([data[k]["fresh"] for k in ("pivot", "reverse", "union")], [1, 5, 5])
        self.assertEqual(data["union"]["native"], {"dead": 615})
        self.assertEqual(data["union"]["independent"], {"dead": 24})
        self.assertEqual(data["union"]["labels"], 2257)
        self.assertEqual(data["union"]["probe"], {"both_exits": 5})

    def test_paired_intervals(self):
        data = self.paired_report("recount.py")
        self.assertEqual(data["union"]["native"], {"dead": 520})
        self.assertEqual(data["union"]["independent"], {"dead": 35})
        self.assertEqual(data["union"]["labels"], 2666)
        self.assertEqual(data["union"]["fresh"], 19)
        self.assertEqual(data["union"]["probe"], dict(both_exits=14, combined=4, undecided=1))
        for phase, total, tried, found, wins in [
            ("paired", 163051, 40966, [8, 6, 6, 12], (3, 4, 600)),
            ("deep", 454315, 113808, [14, 12, 8, 16], (4, 8, 595)),
        ]:
            r = data[phase]
            self.assertEqual(r["parents"], 607)
            self.assertEqual(r["two_targets"]["n"], 472)
            self.assertEqual(r["arms"]["full"]["tried"], total)
            for arm in ["random", "guided"]:
                self.assertEqual(r["arms"][arm]["tried"], tried)
            names = ["one", "random", "guided", "full"]
            self.assertEqual([r["arms"][arm]["fresh"] for arm in names], found)
            self.assertEqual(tuple(r["all_pairs"][k] for k in ("guided", "random", "ties")), wins)
            self.assertEqual(len(r["resistant"]), 1)
            self.assertEqual(set(r["resistant"][0]["examples"]), {"one", "guided", "full"})

    def test_new_ends(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        expected = {
            1: (14574, 14574, 0, 0, 0, 0, 0, 0, 0, 0),
            2: (274572, 38232, 37, 51006, 9, 7, 0, 0, 0, 0),
            3: (5701968, 90486, 273, 178146, 557, 216, 2, 2, 1, 1),
            4: (122048208, 148332, 1257, 854472, 1682, 538, 7, 7, 5, 0),
            5: (2661437088, 326646, 4760, 3318570, 3334, 1078, 8, 8, 6, 0),
            6: (58561071552, 518778, 18258, 12954054, 10216, 3109, 17, 17, 14, 0),
            7: (1298984501376, 753522, 67997, 47723610, 25983, 6187, 84, 84, 34, 0),
        }
        for flags, lengths, total in [
            ([], range(1, 4), (2, 1, 1)),
            (["--longer"], range(4, 8), (84, 34, 0)),
        ]:
            cmd = [sys.executable, "-I", "-B", str(root / "ends" / "run_arms.py"), *flags]
            data = json.loads(subprocess.check_output(cmd, cwd=root, timeout=300))
            self.assertEqual((data["spellings"], data["keys"], data["fresh"]), total)
            self.assertEqual(data["native"], {"dead": total[2]} if total[2] else {})
            self.assertEqual(data["independent"], {"dead": total[2]} if total[2] else {})
            self.assertEqual(data["probe"], {} if flags else {"both_exits": 1})
            for n in lengths:
                row = data["lengths"][str(n)]
                self.assertEqual(row["attempts"], row["existing"] + row["collision"] + row["new"])
                self.assertEqual(row["new"], row["counts"][0])
                self.assertEqual(
                    (
                        row["attempts"],
                        row["existing"],
                        row["ends"],
                        *row["counts"][:4],
                        row["spellings"],
                        row["keys"],
                        row["fresh"],
                    ),
                    expected[n],
                )

    def test_pool_joins(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        data = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "pool" / "run_arms.py")],
                cwd=root,
                timeout=300,
            )
        )
        self.assertEqual(data["tails"], {"0": 891, "1": 25591, "2": 206})
        self.assertEqual(data["parts"], 35)
        self.assertEqual(data["all"], dict(spellings=1373, orders=645, keys=609, fresh=12))
        for name, counts, spellings, orders, keys, fresh in [
            ("control", [5448972, 25396, 11320, 5364, 2743], 398, 356, 356, 0),
            ("broad", [67620852, 190581, 73696, 33747, 14470], 1212, 578, 544, 9),
            ("short", [2020194, 34400, 19850, 9470, 6694], 988, 618, 605, 8),
        ]:
            self.assertEqual(
                data["families"][name],
                dict(counts=counts, spellings=spellings, orders=orders, keys=keys, fresh=fresh),
            )
        self.assertEqual(data["probe"], {"both_exits": 12})
        self.assertEqual(data["native"], {"dead": 12})
        self.assertEqual(data["independent"], {"dead": 12})

    def test_capped_label_stops_replay(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        code = """
import io, json, sys, tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch
sys.path.insert(0, sys.argv[1])
from resistant import labels
route = "366663666466646646664664666466466644666466646666"
answer = dict(status="capped", nodes=1000000, cursor="test")
worker = MagicMock()
worker.stdout = io.StringIO("-1 1000000 test" + chr(10))
worker.wait.return_value = 0
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)
    with patch.object(labels, "digest", return_value="test"), \\
         patch.object(labels.subprocess, "Popen") as popen, \\
         patch.object(labels.v, "finish", return_value=answer):
        popen.return_value.__enter__.return_value = worker
        labels.replay_labels(None, [(route, 0), (route, 1)], dest, dest / "cache", lambda: False)
    assert json.loads((dest / "unresolved.json").read_bytes()) == dict(route=route, origin=0, **answer)
    assert not (dest / "cache" / "0000.json").exists()
    assert not (dest / "record.json").exists()
    worker.stdin.write.assert_called_once()
"""
        subprocess.check_output(
            [sys.executable, "-I", "-B", "-c", code, str(root)], cwd=root, timeout=30
        )

    def test_splices(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "map_elites"
        data = json.loads(
            subprocess.check_output(
                [sys.executable, "-I", "-B", str(root / "splices" / "run_arms.py")],
                cwd=root,
                timeout=300,
            )
        )
        for name, counts, spellings, keys, fresh in [
            ("three", [27265974, 234424, 150950, 111473, 4792], 398, 356, 2),
            ("four", [115447656, 190876, 12785, 742, 65], 8, 8, 0),
            ("both", [142713630, 425300, 163735, 112215, 4857], 398, 356, 2),
        ]:
            self.assertEqual(
                data[name], dict(counts=counts, spellings=spellings, keys=keys, fresh=fresh)
            )
        self.assertEqual(data["probe"], {"both_exits": 2})
        self.assertEqual(data["exact"], {"dead": 2})
        self.assertEqual(data["independent"], {"dead": 2})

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
