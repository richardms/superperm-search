from itertools import permutations

from superperm import evaluate
from superperm.insertgen import Grower, detour, perms_to_string, rot, string_to_perms
from superperm.macrogen import parse
from superperm.wordgen import replay, to_words

N5 = ("123451234152341253412354123145231425314235142315423124531243512431524312543121345213425134215342"
      "135421324513241532413524132541321453214352143251432154321")


def test_detour_walks_fresh_cycles_and_returns():
    for n in (5, 6):
        for q in list(permutations(range(n)))[:40]:
            d = detour(q)
            assert len(d) == n * (n - 2) == len(set(d)) and q not in d
            last = d[-1]
            assert last[2:] + (last[1], last[0]) == rot(q)       # one more step lands on q's rotation


def test_string_and_permutation_list_round_trip():
    seq = string_to_perms(N5, 5)
    assert len(seq) == 120 and perms_to_string(seq) == N5


def test_grower_insert_and_remove():
    n = 5
    base = [tuple(range(n))]
    for _ in range(n - 1):
        base.append(rot(base[-1]))
    g = Grower(base)
    q = base[0]
    assert g.free(q)
    g.insert(q)
    assert len(g.seq) == n + n * (n - 2) and len(set(g.seq)) == len(g.seq)
    s = g.string()
    assert evaluate(s, n).repeats == 0 and evaluate(s, n).found == len(g.seq)
    assert len(s) == n + (len(g.seq) - 1) + (n - 1)              # n-1 costly tokens for the detour
    g.remove(q)
    assert g.seq == base and g.free(q)


def test_parse_reproduces_a_known_string():
    vocab = sorted(set(to_words(N5, 5)[1:]))
    acts = parse(to_words(N5, 5), 5, None, vocab)
    assert acts is not None
    assert replay([(h, r) for h, r, _ in acts], 5) == N5
