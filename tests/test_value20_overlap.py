"""Archive scope and sample matching for #143."""
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments" / "every_path"))
from value20_overlap import matches, mirror, parse, prior  # noqa: E402
from superperm.routes import lay  # noqa: E402


def test_value20_sources_and_mirror_duplicates(tmp_path):
    sources = prior()
    assert len(sources) == 411
    assert sum(all(n != 5 and j in ("", "321", "4321") for n, j in parse(s)) for s in sources) == 298
    for s in sources:
        assert s <= mirror(s)
        path = lay(s)
        assert path.score == 20 and 59 <= len(path.rows) <= 70

    # A square also present among the one-stretch replacements.
    s = "44664666446664666446664664466646664466466644666466644666466446664666"
    assert mirror(s) != s
    sample = tmp_path / "sample.jsonl"
    sample.write_text(json.dumps({"route": mirror(s)}) + "\n")
    repeat = tmp_path / "repeat.jsonl.gz"
    with gzip.open(repeat, "wt") as f:
        for text in (s, "666466646646664666"):
            print(json.dumps({"route": text}), file=f)
    assert list(matches([sample, repeat], sources)) == [{"route": mirror(s), "issues": [105, 132]}]


def test_published_samples_and_prior_coverage():
    from value20_overlap import ROOT, records

    data = ROOT / "data"
    folder = data / "record_lengths"
    samples = [folder / v["file"] for v in json.loads((folder / "counts.json").read_text()).values()]
    routes = {min(s, mirror(s)) for file in samples for d in records(file) for s in [d["route"]]}
    assert len(routes) == 7287
    earlier = data / "every_path" / "verdicts_value20_to_58_rows.jsonl.gz"
    assert sum(d["result"] == "dead" and d["route"] in routes for d in records(earlier)) == 45

    sources = prior()
    beyond = [parse(s) for s in sources if len(parse(s)) > 64]
    assert len(beyond) == 277
    assert sum(all(n != 5 and j in ("", "321", "4321") for n, j in rows) for rows in beyond) == 200
    assert not list(matches(samples, sources))
