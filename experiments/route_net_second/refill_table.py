"""Summary of refill.py.  usage: refill_table.py OUT.jsonl..."""
import collections
import json
import sys

rows = [json.loads(x) for f in sys.argv[1:] for x in open(f)]
for goal, name in ((20, "5,904"), (15, "5,905 (control)")):
    for fam in ("old", "second"):
        for end in (False, True):
            z = [r for r in rows if (r["goal"], r["family"], r["open_end"]) == (goal, fam, end)]
            if not z:
                continue
            print(f"{name}, {fam} family, {'open end' if end else 'fixed'}: {len(z)} jobs")
            for m in ("net", "habit_4096"):
                q = [r["methods"][m] for r in z]
                checked = {t: c["verdict"] for x in q for t, c in x["checked"].items()}
                print(f"  {m:10s} {sum(x['ms'] for x in q) / 1000:6.0f} s search, {sum(x['check_ms'] for x in q) / 1000:5.0f} s check; jobs with a fill {sum(x['finished'] > 0 for x in q)}, "
                      f"fills {sum(x['finished'] for x in q)}, known {sum(x['known'] for x in q)}; jobs with a pass {sum(x['passed'] > 0 for x in q)}, "
                      f"passes {sum(x['passed'] for x in q)}, checked {sum(len(x['checked']) for x in q)}, different {len(checked)}, {dict(collections.Counter(checked.values()))}; "
                      f"least stranded {sorted(x['least_stranded'] for x in q if x['least_stranded'] is not None)[:8]}")
