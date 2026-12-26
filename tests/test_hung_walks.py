"""Pin the canonical representatives published in #113, including the asymmetric ones."""

from hashlib import sha256

from experiments.hung_walks import CASES, renamed, representatives


def test_independent_walks():
    # Each row starts with the asymmetric string, then the two symmetric strings.
    expected = (
        ("0dbd2a415b0afe46", "85735450aa41d7c5", "e71ca5615687efe3"),
        ("974305fad910308a", "37dcab4c236f08d8", "d8df8dddb7fb8726"),
    )
    assert len(CASES) == len(expected)
    for case, (asymmetric, *symmetric) in zip(CASES, expected):
        words = representatives(case)
        assert len(words) == 3
        by_prefix = {sha256(w.encode()).hexdigest()[:16]: w == renamed(w[::-1]) for w in words}
        assert by_prefix == {asymmetric: False, **dict.fromkeys(symmetric, True)}
