"""Direct, solver-independent witness check for the +1 gap move in issue #182."""
import hashlib
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def canonical_sha(s):
    def renumber(t):
        return t.translate(str.maketrans("".join(dict.fromkeys(t)), "1234567"))
    return hashlib.sha256(min(renumber(s), renumber(s[::-1])).encode()).hexdigest()[:16]


def test_uphill_gap_witness():
    d = json.loads((ROOT / "data/gap_move_codex/uphill_5906.json").read_text())
    source = "".join((ROOT / d["source_path"]).read_text().split())
    assert len(source) == d["source_length"] == 5905
    assert canonical_sha(source) == d["source_sha"] == "8bcbac693976c23e"
    z = d["symbol"]
    base, old = [], set()
    for c in source:
        if c == z:
            assert len(base) not in old
            old.add(len(base))
        else:
            base.append(c)
    remove, add = set(d["removed"]), set(d["added"])
    assert len(remove) == 24 and len(add) == 25
    assert remove <= old and not (old & add)
    new = old - remove | add
    assert all(0 <= i <= len(base) for i in new)
    witness = "".join((z if i in new else "") + c for i, c in enumerate(base + [""]))
    assert witness == d["string"] and len(witness) == d["length"] == 5906
    assert witness.replace(z, "") == source.replace(z, "")
    assert canonical_sha(witness) == d["canonical_sha"] == "6e11b5748909130b"
    perms = set(map("".join, itertools.permutations("1234567")))
    for s in (source, witness):
        assert set(s) == set("1234567")
        assert perms <= {s[i:i + 7] for i in range(len(s) - 6)}
