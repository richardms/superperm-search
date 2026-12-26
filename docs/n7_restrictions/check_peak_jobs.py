"""Check the complete 21 December High.cpp job ledger for issue #5.

This audits coverage and balances, without regenerating paths or prices.
Use peaks.cpp --historical to rerun the underlying search.
"""

from hashlib import sha256
from pathlib import Path

RECEIPT = Path(__file__).with_name("peak_jobs.txt")
LENGTHS = (65, 68, 71, 74, 83, 95)
# Endpoints, eligible, rejected by old/new weights, reserve, survivors.
TOTALS = (
    (1410261, 1134986, 353126, 781860, 0, 0),
    (983491, 589027, 308489, 280538, 0, 0),
    (638660, 234632, 129134, 105498, 0, 0),
    (362442, 61174, 35645, 25529, 0, 0),
    (27840, 151, 125, 26, 0, 0),
    (0, 0, 0, 0, 0, 0),
)
SAMPLE = (12, 54, 1937, 3874, 4801)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_peak_jobs(path=RECEIPT):
    """Expand the sparse ledger in the original worker's stable job order."""
    lines = [s.split() for s in Path(path).read_text(encoding="ascii").splitlines()
             if s and not s.startswith("#")]
    jobs = []
    for seed, words in enumerate(lines[:3954]):
        t, score, *visits = map(int, words)
        require(20 <= t <= 48 and 15 <= score <= 20 and (2*t-score) % 3 == 0,
                f"bad peak parameters at seed {seed}")
        split = t <= 24 or score >= 17
        require(len(visits) == (23 if split else 1) and min(visits) >= 0,
                f"wrong join partition at seed {seed}")
        for start, count in enumerate(visits, 5):
            jobs.append((seed, start, start + 1 if split else 28, t, score, count))

    # In peaks.cpp the initial seed order is descending, within-seed order
    # ascending. Equal sort keys retain this initial order.
    jobs.sort(key=lambda j: (1400 * (3*j[3] - 2*j[4]) - j[1], -j[0]))
    require(len(jobs) == 19068, "incomplete schedule")
    masks = [0] * 3954
    for seed, start, stop, *_ in jobs:
        for join in range(start, stop):
            bit = 1 << (join - 5)
            require(not masks[seed] & bit, f"repeated join at seed {seed}")
            masks[seed] |= bit
    require(all(m == (1 << 23) - 1 for m in masks), "missing four-join")

    # Each nonempty endpoint line lists increasing lengths. Absent groups
    # and trailing fields are zero. Every other job had no endpoints.
    records = {}
    previous = -1
    for key, *groups in lines[3954:]:
        job = int(key)
        require(previous < job < len(jobs) and 1 <= len(groups) <= len(LENGTHS),
                f"bad endpoint record {job}")
        previous = job
        flat = []
        for length, group in zip(LENGTHS, groups):
            fields = list(map(int, group.split(",")))
            require(1 <= len(fields) <= 6 and min(fields) >= 0, f"bad counts at job {job}")
            fields.extend([0] * (6 - len(fields)))
            raw, eligible, reused, new, reserve, passed = fields
            require(raw >= eligible == reused + new + reserve + passed and not passed,
                    f"unbalanced or surviving endpoint at job {job}, length {length}")
            flat.extend(fields)
        require(raw > 0, f"trailing empty length at job {job}")
        records[job] = flat + [0] * (36 - len(flat))

    # Digest of expanded original byjob.txt columns 0..6, 13..48, one
    # ASCII space between integers and LF per row. Detects transfers of
    # counts between jobs even when all the totals are unchanged.
    digest = sha256()
    total = [0] * 36
    sample = [0] * 36
    for i, job in enumerate(jobs):
        fields = records.get(i, [0] * 36)
        digest.update((" ".join(map(str, (i, *job, *fields))) + "\n").encode("ascii"))
        for j, value in enumerate(fields):
            total[j] += value
            if i in SAMPLE:
                sample[j] += value

    require(sum(job[-1] for job in jobs) == 38472975505, "visit total changed")
    for i, length in enumerate(LENGTHS):
        require(tuple(total[6*i:6*i+6]) == TOTALS[i], f"changed totals at length {length}")
    require(sum(jobs[i][-1] for i in SAMPLE) == 53199000
            and sample[::6] == [506, 520, 221, 233, 2, 0]
            and sample[1::6] == [434, 196, 53, 10, 0, 0], "historical sample changed")
    require(digest.hexdigest() == "c6b09b52feb1bce595791c9e812a26e27990fca3cee40a99932927c14b4e68b1",
            "expanded job records have changed")
    print(f"Historical peak ledger (no search): {len(jobs):,} jobs, {len(masks)*23:,} seed/joins, "
          f"{sum(total[::6]):,} endpoints, {sum(total[1::6]):,} eligible, {sum(total[5::6])} survivors")


if __name__ == "__main__":
    check_peak_jobs()
