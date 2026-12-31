"""Exercise regeneration without rewriting the real corpus or running the full census."""
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("ortools")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/gather_corpus"))
import families
import gather


@pytest.mark.parametrize("source", ["missing", "empty", "removed", "known", "first", "rediscovered",
                                    "removed_rediscovered"])
def test_keep_discoveries(tmp_path, monkeypatch, source):
    word = (ROOT / "data/corpus/gathered/strings_5905.txt").read_text().split()[0]
    old = dict(file="gathered/strings_5905.txt", line=1, source="results", length=len(word), string=word,
               sha=gather.sha(word), technique="original", found="2026-12-01", also_found_by=["second"], main_path=None)
    monkeypatch.setattr(gather, "ROOT", tmp_path)
    monkeypatch.setattr(gather, "read_index", lambda: [old])
    first = [dict(string=word, main_path=None, file="strings_5905.txt")] if source == "first" else []
    monkeypatch.setattr(gather, "first_corpus", lambda: first)
    monkeypatch.setattr(gather, "ninety_eight", set)
    files = [] if source.startswith("removed") else ["results"]
    if source == "known":
        directory = tmp_path / "data/known"
        directory.mkdir(parents=True)
        (directory / "record.txt").write_text(word)
    if source != "missing":
        (tmp_path / "results").write_text("")
    if source.endswith("rediscovered"):
        (tmp_path / "later").write_text(word)
        files.append("later")
    monkeypatch.setattr(gather, "SOURCES", [gather.S("third", "other", None, "", "new", files)])
    entries, _ = gather.gather(None, None)
    if source in ("known", "first"):
        assert entries == first
    else:
        entry, = entries
        assert entry["string"] == word and entry["technique"] == "original"
        assert (entry["source"], entry["found"]) == ("results", "2026-12-01")
        expected = ["second", "third"] if source.endswith("rediscovered") else ["second"]
        assert sorted(entry["also_found_by"]) == expected


def test_failed_rebuild_cannot_reuse_previous_matrix(tmp_path, monkeypatch):
    x = np.ones((1, 840), dtype=np.uint8)
    (tmp_path / "sets").write_bytes(bytes(840))
    out = tmp_path / "out"
    np.array([0], np.int32).tofile(out)
    monkeypatch.setattr(families, "maps", lambda: [])
    results = iter([None, b"x", np.array([840], np.int32).tobytes()])

    def run(cmd, check):
        if cmd[0] != "g++":
            data = next(results)
            if data is None:
                raise subprocess.CalledProcessError(1, cmd)
            Path(cmd[3]).write_bytes(data)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(subprocess.CalledProcessError):
        families.shared_all(x, tmp_path)
    with pytest.raises(ValueError):
        families.shared_all(x, tmp_path)
    assert not out.exists()
    for _ in range(2):
        assert families.shared_all(x, tmp_path).tolist() == [[840]]


@pytest.mark.parametrize("mode", ["append_earlier", "source_reordered", "removed_source"])
def test_existing_lines_stay_put_on_append(tmp_path, monkeypatch, mode):
    a, b, c = (ROOT / "data/corpus/gathered/strings_5906.txt").read_text().split()[:3]

    def entry(word, source, line):
        return dict(file="gathered/strings_5906.txt", line=line, source=source, length=len(word),
                    string=word, sha=gather.sha(word), technique="original", found="2026-12-01",
                    main_path=None)
    old = [entry(a, "early", 1), entry(b, "late", 2)]
    monkeypatch.setattr(gather, "ROOT", tmp_path)
    monkeypatch.setattr(gather, "read_index", lambda: old)
    monkeypatch.setattr(gather, "first_corpus", lambda: [])
    monkeypatch.setattr(gather, "ninety_eight", set)
    monkeypatch.setattr(gather, "main_path_of", lambda _: None)
    sources = ["early", "late"]
    if mode == "append_earlier":
        (tmp_path / "early").write_text(a + "\n" + c + "\n")
        (tmp_path / "late").write_text(b + "\n")
    elif mode == "source_reordered":
        old[1]["source"] = "early"
        (tmp_path / "early").write_text(b + "\n" + c + "\n" + a + "\n")
        (tmp_path / "late").write_text("")
    else:
        sources = ["early"]
        (tmp_path / "early").write_text(a + "\n" + c + "\n")
    monkeypatch.setattr(gather, "SOURCES", [gather.S("original", "original", None, "2026-12-01", "new",
                                                     sources)])
    entries, _ = gather.gather(None, None)
    assert [(gather.sha(e["string"]), e["line"]) for e in entries] == [
        (gather.sha(w), i) for i, w in enumerate((a, b, c), 1)]
