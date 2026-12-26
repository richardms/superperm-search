"""Reconcile the 23 December mixed results against the original option keys.

The peak audit checks receipts. The short-companion checker supplies its
per-target coverage and nesting tests. Issue 12 is a separate, conditional
view of the remaining rows, with a comment ID for each reported type.
"""
import argparse
import csv
from pathlib import Path
import sys
from typing import NamedTuple

if __package__:
    from . import short_companions as short
    from .fixed_peaks import audit
else:
    import short_companions as short
    from fixed_peaks import audit

HERE = Path(__file__).resolve().parent


class Option(NamedTuple):
    r: int
    x: int
    G: int
    t: int
    h: int
    y: int
    B: int

    @property
    def profile(self):
        return self.r, self.x, self.G

    @property
    def target(self):
        return self.t, self.h, self.y, self.r, self.B

    def four_on_main(self):
        assert self.x == self.y == 0
        return self._replace(r=self.r-1, x=1, G=self.G+1)

    def four_on_companion(self):
        assert self.x == self.y == 0
        return self._replace(t=self.t-1, h=self.h-6, y=1)


# github.com/richardms/superperm-search/issues/12#issuecomment-<id>
# Ordinary companions only, indexed by (rows, holes). Do not count the
# unfinished second table of the 13:10 update or the queued 17:15 work.
REPORTS = {
    7958998328: [(30, 20), (31, 21), (31, 22), (32, 23)],
    7963073022: [(17, 15)],
    7964739809: [(26, 18)],
    7966521015: [(21, 16), (22, 17), (23, 17), (23, 18), (24, 19), (27, 18),
                 (27, 19), (28, 19), (29, 20), (29, 21), (31, 23), (33, 23),
                 (35, 25)],
    7971676527: [(22, 15), (24, 17), (25, 17), (25, 18), (25, 19), (26, 19),
                 (27, 20), (28, 20), (28, 21), (30, 22), (32, 22), (33, 24)],
    7985590114: [(18, 16), (22, 16), (23, 16), (24, 16), (24, 18), (25, 20),
                 (34, 24)],
    7993828105: [(20, 16), (21, 17), (26, 21), (34, 25), (36, 26), (37, 27)],
    8001716266: [(17, 14), (18, 14), (18, 15), (19, 15), (19, 16), (20, 17),
                 (22, 18), (23, 19), (27, 21), (29, 22), (30, 23), (32, 24),
                 (35, 26), (36, 27)],
}


def size(options):
    return len(options), len({o.profile for o in options})


def read_options():
    with (HERE / "mixed_options.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    options = {}
    for row in rows:
        o = Option(*(int(row[k]) for k in ("r", "x", "G", "companion_rows",
                                           "companion_holes", "companion_excess", "pure_loops")))
        assert o not in options and int(row["stage"]) == 8-o.x
        assert o.r + o.t + o.B == 97-o.x-o.y
        g = 2*o.t - 3*o.h - 15*o.y
        assert int(row["companion_score"]) == g and o.t + g == 99-o.r-o.G
        options[o] = row
    assert size(options) == (755, 173)
    return options


# PR #57 adds three targets and certifies two more by nesting.
SECOND_DIRECT = {(13, 10, 0, r, 84-r) for r in (82, 83, 84)}
SECOND_NESTED = {(14, 11, 0, r, 83-r) for r in (82, 83)}
# The first four searches of the 24 December queue add eight targets and
# certify eleven more by nesting. The four-row search also lists the mains
# of 88 rows. Its own type has no option there, so that row is only a source.
QUEUE_DIRECT = ({(4, 0, 1, 89, 3)}
                | {(10, 10, 0, r, 87-r) for r in (85, 86, 87)}
                | {(10, 6, 0, r, 87-r) for r in (79, 80)}
                | {(12, 8, 0, r, 85-r) for r in (79, 80)})
QUEUE_NESTED = ({(5, 1, 1, 89, 2), (6, 7, 0, 88, 3), (6, 7, 0, 89, 2),
                 (7, 8, 0, 88, 2), (7, 8, 0, 89, 1)}
                | {(15, 12, 0, r, 82-r) for r in range(76, 82)})
QUEUE_SOURCE = {(4, 0, 1, 88, 4)}
# The fifth search of the queue lists the mains of 90 to 92 rows beside the
# classes of the four-row companion: three more targets of its own, and five
# more by nesting. After it no short companion with a four is left.
LAST_DIRECT = {(4, 0, 1, r, 92-r) for r in (90, 91, 92)}
LAST_NESTED = {(5, 1, 1, 90, 1), (5, 1, 1, 91, 0), (6, 7, 0, 90, 1),
               (6, 7, 0, 91, 0), (7, 8, 0, 90, 0)}
# The search beside the five classes of the one-row companion lists the mains
# of 85 to 87 rows: the three targets of its own type, and seven more by
# nesting in the companions of two, six and twelve rows.
ONE_ROW_DIRECT = {(1, 1, 0, r, 96-r) for r in (85, 86, 87)}
ONE_ROW_NESTED = ({(2, 2, 0, r, 95-r) for r in (85, 86, 87)}
                  | {(6, 6, 0, r, 91-r) for r in (85, 86, 87)}
                  | {(12, 12, 0, 85, 0)})
LATER = ((SECOND_DIRECT, SECOND_NESTED), (QUEUE_DIRECT, QUEUE_NESTED),
         (LAST_DIRECT, LAST_NESTED), (ONE_ROW_DIRECT, ONE_ROW_NESTED))


def check_short_targets(direct, nested):
    assert not direct & nested
    later_direct = set().union(*(stage[0] for stage in LATER))
    later_nested = set().union(*(stage[1] for stage in LATER))
    assert (len(direct - later_direct), len(nested - later_nested)) == (37, 6)
    # Each later stage counts completely or not at all.
    for stage in LATER:
        added = direct & stage[0], nested & stage[1]
        assert added == (set(), set()) or added == stage


def short_options(options):
    # This rechecks coverage separately for every reported target, including
    # the partial-type exception. Run short_companions.py for the full replay.
    runs = short.read_runs()
    # Coverage alone excludes nothing: a row that reports a lead leaves its
    # option open. check_profiles counts the searched targets whatever they
    # found, and only the nesting test looks at the leads of its source rows.
    assert all(r["leads"] == "0" for r in runs), "a row of short_companions.csv reports a lead"
    counts = short.check_profiles(verbose=False)
    direct = {tuple(int(r[k]) for k in ("t", "h", "y", "main_rows", "pure_loops"))
              for r in runs
              if tuple(int(r[k]) for k in ("t", "h", "y")) not in short.PARTIAL_TYPES}
    nested = set(short.settled_by_nesting())
    # The source row is in the table exactly when its search is. It is no
    # option, and check_profiles requires that an option follows from it.
    assert (direct & QUEUE_SOURCE == QUEUE_SOURCE) == (QUEUE_DIRECT <= direct)
    direct -= QUEUE_SOURCE
    check_short_targets(direct, nested)
    hit = {o for o in options if o.x == 0 and o.target in direct | nested}
    assert {o.target for o in hit} == direct | nested
    for (r, g), (n, done) in counts.items():
        assert n == sum(o.profile == (r, 0, g) for o in options)
        assert done == sum(o.profile == (r, 0, g) for o in hit)
    return hit


STAGE7 = {
    Option(75, 1, 3, 21, 14, 0, 0),
    Option(84, 1, 3, 10, 6, 0, 2),
    Option(84, 1, 3, 12, 8, 0, 0),
    Option(85, 1, 2, 10, 6, 0, 1),
    Option(86, 1, 1, 10, 6, 0, 0),
}


def exchange(options):
    ordinary = {o for o in options if not o.x and not o.y}
    four = {o for o in options if o.y}
    main = {o for o in ordinary if o.four_on_main() in options}
    companion = {o for o in ordinary if o.four_on_companion() in options}
    assert {o for o in options if o.x} == STAGE7
    assert {o.four_on_main() for o in main} == STAGE7
    assert not main & companion
    # Short companions with a four are left until the search at 90 to 92 rows is in.
    assert {o.t for o in four if o.t < 62} in ({4, 5}, set())
    assert {o.t for o in four if o.t >= 62} == {*range(62, 85), 87}
    assert all(o.r <= 34 or o.r >= 89 for o in four)
    assert {o for o in four if o.t != 4} == {o.four_on_companion() for o in companion}
    return (len(ordinary), len(ordinary-main), len(ordinary-companion),
            len(ordinary-main-companion), len(four))


def minimum_peaks():
    """Side lengths and outer row sizes at the smallest possible larger peak.

    These are arithmetic filters only. Read each side from the four outwards.
    A side of k rows and h holes finishes at 2*k - 3*h. Its penultimate
    running score must also be no greater than the peak.
    """
    for r, _, G in sorted({o.profile for o in STAGE7}):
        target = 15 + G
        peak = (target + 1) // 2
        low = target - peak
        splits = [k for k in range(1, r)
                  if 2*k >= peak and (2*k - peak) % 3 == 0
                  and 2*(r-k) >= low and (2*(r-k) - low) % 3 == 0]
        ends = [min(m for m in range(1, 7) if s - (3*m-16) <= peak)
                for s in (peak, low)]
        yield r, peak, low, splits, ends


def reconcile():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    records = read_options()
    _, totals = audit.check()
    peaks = {o for o in records if o.x == 1 and o.G == 4}
    assert size(peaks) == (4, 3) and {o.r for o in peaks} == set(totals)
    assert all(survivors == 0 for _, _, survivors in totals.values())
    fixed = short_options(records)
    assert not peaks & fixed
    # Replay the dated #25 figures first, even when the table includes #57
    # and the queue of 24 December.
    second = {o for o in fixed if o.target in SECOND_DIRECT | SECOND_NESTED}
    queue = {o for o in fixed if o.target in QUEUE_DIRECT | QUEUE_NESTED}
    last = {o for o in fixed if o.target in LAST_DIRECT | LAST_NESTED}
    one_row = {o for o in fixed if o.target in ONE_ROW_DIRECT | ONE_ROW_NESTED}
    remaining = set(records) - (fixed - second - queue - last - one_row) - peaks
    assert size(remaining) == (708, 166)
    assert exchange(remaining) == (617, 612, 535, 530, 86)
    plain = {o.profile for o in remaining if o.x == o.y == 0}
    four = {o.profile for o in remaining if o.y}
    assert (len(plain-four), len(plain & four)) == (129, 32)
    assert four-plain == {(92, 0, 10)}
    assert size({o for o in remaining if not o.x and o.G == 8}) == (40, 9)
    # Section 8.5 of exchange.md requires an extra tie-break. Its two
    # remaining options are still open in the main figures.
    moved = {o for o in remaining if o.t == 1 and o.B < 2}
    assert {(o.r, o.G, o.B) for o in moved} == {(96, 3, 0), (95, 4, 1)}
    assert size(remaining - moved) == (706, 165)
    assert {(o.r, int(records[o]["J"])) for o in STAGE7} == {
        (75, -10), (84, -13), (85, -16), (86, -19)}
    # Exact keys prevent double counting. No Stage 7 result is inferred from
    # a search over ordinary mains, even with an identical companion.
    source = {pair: ref for ref, pairs in REPORTS.items() for pair in pairs}
    assert len(source) == sum(map(len, REPORTS.values())) == 58
    reported = {o: source[o.t, o.h] for o in records
                if o.x == o.y == 0 and (o.t, o.h) in source}
    assert {(o.t, o.h) for o in reported} == set(source)
    assert len(reported) == 352 and set(reported) <= remaining
    extra = remaining - set(reported)
    assert size(extra) == (356, 122)
    assert size(extra - moved) == (354, 121)
    assert exchange(extra) == (265, 260, 183, 178, 86)
    if second:
        assert not second & reported.keys()
        remaining -= second
        assert size(remaining) == (703, 164)
        assert exchange(remaining) == (612, 607, 530, 525, 86)
        assert size(remaining - moved) == (701, 163)
        assert size(remaining - reported.keys() - moved) == (349, 119)
        assert size(remaining - reported.keys()) == (351, 120)
    if queue:
        # The queue follows #57. Its companions have at most 16 rows, so
        # none of its options is among the issue 12 reports.
        assert second and not queue & reported.keys()
        assert len(queue) == 19 and sum(o.y for o in queue) == 2
        emptied = {o.profile for o in remaining} - {o.profile for o in remaining - queue}
        assert emptied == {(89, 0, 13), (88, 0, 14), (81, 0, 9), (80, 0, 7)}
        remaining -= queue
        assert size(remaining) == (684, 160)
        assert exchange(remaining) == (595, 590, 514, 509, 84)
        plain = {o.profile for o in remaining if o.x == o.y == 0}
        four = {o.profile for o in remaining if o.y}
        assert (len(plain-four), len(plain & four)) == (124, 31)
        assert four-plain == {(92, 0, 10)}
        # A short companion with a four is left only beside mains of 90 to 92 rows.
        assert {(o.t, o.r) for o in remaining if o.y and o.t < 62} == {
            (4, 90), (4, 91), (4, 92), (5, 90), (5, 91)}
        assert size(remaining - moved) == (682, 159)
        assert size(remaining - reported.keys() - moved) == (330, 110)
        assert size(remaining - reported.keys()) == (332, 111)
    if last:
        # The fifth search follows the other four of the queue.
        assert queue and not last & reported.keys()
        assert len(last) == 8 and sum(o.y for o in last) == 5
        emptied = {o.profile for o in remaining} - {o.profile for o in remaining - last}
        assert emptied == {(90, 0, 12), (91, 0, 11), (92, 0, 10)}
        remaining -= last
        assert size(remaining) == (676, 157)
        assert exchange(remaining) == (592, 587, 513, 508, 79)
        plain = {o.profile for o in remaining if o.x == o.y == 0}
        four = {o.profile for o in remaining if o.y}
        assert (len(plain-four), len(plain & four)) == (124, 29)
        # No profile requires a four on the companion any more, and no short
        # companion with a four is left: such a main has at most 34 rows.
        assert not four-plain
        assert all(o.t >= 62 and o.r <= 34 for o in remaining if o.y)
        assert size(remaining - moved) == (674, 156)
        assert size(remaining - reported.keys() - moved) == (322, 107)
        assert size(remaining - reported.keys()) == (324, 108)
    if one_row:
        # The seventh search follows the queue. Its companions are ordinary
        # and have at most twelve rows.
        assert last and not one_row & reported.keys()
        assert len(one_row) == 10 and not any(o.y for o in one_row)
        emptied = {o.profile for o in remaining} - {o.profile for o in remaining - one_row}
        assert emptied == {(85, 0, 14), (86, 0, 13), (87, 0, 12)}
        remaining -= one_row
        assert size(remaining) == (666, 154)
        assert exchange(remaining) == (582, 577, 503, 498, 79)
        plain = {o.profile for o in remaining if o.x == o.y == 0}
        four = {o.profile for o in remaining if o.y}
        assert (len(plain-four), len(plain & four)) == (121, 29)
        assert not four-plain
        assert size(remaining - moved) == (664, 153)
        assert size(remaining - reported.keys() - moved) == (312, 104)
        assert size(remaining - reported.keys()) == (314, 105)
    return records, fixed, peaks, remaining, reported


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="write all 755 options with their status")
    args = parser.parse_args()
    records, fixed, peaks, remaining, reported = reconcile()
    if args.csv:
        fields = list(next(iter(records.values()))) + ["repository_status", "issue12_comment"]
        writer = csv.DictWriter(sys.stdout, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for o, row in records.items():
            status = "short_companion" if o in fixed else "stage7_peaks" if o in peaks else "open"
            writer.writerow(dict(row, repository_status=status, issue12_comment=reported.get(o, "")))
        return
    print("options, profiles")
    print("21 December", *size(records))
    print("After short companions", *size(set(records)-fixed))
    print("After Stage 7 peaks", *size(remaining))
    print("Conditional on issue 12 through 17:15 UTC", *size(remaining-set(reported)))
    print("Ordinary options, no main partner, no companion partner, neither, four on companion")
    print(*exchange(remaining))
    print("Main rows, side scores at minimum peak, possible first-side lengths, minimum outer rows")
    for r, a, b, splits, ends in minimum_peaks():
        print(r, a, b, splits, ends)


if __name__ == "__main__":
    main()
