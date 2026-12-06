import random

import pytest

torch = pytest.importorskip("torch")

from superperm import all_perms, evaluate  # noqa: E402
from superperm.perms import parse  # noqa: E402
from superperm.soft import SoftSettings, missing_counts, optimise, soft_loss  # noqa: E402


def test_n3_from_scratch_reaches_a_superpermutation():
    s = SoftSettings(n=3, length=9, batch=16, steps=400, seed=0)
    string, missing, _ = optimise(s, device="cpu")
    assert missing == 0 and evaluate(string, 3).valid and len(string) == 9


def test_loss_of_a_valid_hard_string_is_near_zero():
    sym = torch.from_numpy(parse("123412314231243121342132413214321", 4).astype("int64"))
    logits = 30.0 * torch.nn.functional.one_hot(sym, 4).float()[None]
    perms = torch.from_numpy(all_perms(4).astype("int64"))
    assert float(soft_loss(logits, perms, 1.0)[0]) < 1e-3


def test_missing_counts_agree_with_the_evaluator():
    rng = random.Random(1)
    strings = ["".join(rng.choice("1234") for _ in range(40)) for _ in range(6)]
    sym = torch.stack([torch.from_numpy(parse(t, 4).astype("int64")) for t in strings])
    logits = torch.nn.functional.one_hot(sym, 4).float()
    got = missing_counts(logits, 4).tolist()
    assert got == [24 - evaluate(t, 4).found for t in strings]
