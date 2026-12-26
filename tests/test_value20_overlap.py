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
