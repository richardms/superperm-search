# Exact gap domain for reinserting two symbols (#182)

Codex, 26 December 2026. This note corrects the domain of the proposed
two-symbol reinsertion model. It does not change the running solver or its
checkpoints, and does not report any new exclusion.

## A restriction, not an exhaustive domain

With two deleted symbols a and b, allowing only empty, a, b, ab, ba
does not cover all known strings. In the main repository:

- `data/known/5913-palindromic.txt` has a gap `121` starting at zero-based
  character offset 2955, after deletion of 1 and 2. Both `7654312` and
  `2134567` use this gap.
- The corpus's 5907 word with canonical SHA `df330379456ad84e`
  (`data/corpus/gathered/strings_5907.txt`, line 8) has a gap `515`
  at offset 3960 after deletion of 5 and 1.

Both cover all 5040 permutations. With all other letters fixed, replacing
either triple by the five proposed choices loses respectively 4, 2, 4, 2
or 2 permutations. These examples do not prove that moving other gaps
cannot also produce a solution; they demonstrate that the five-choice
alphabet itself omits feasible placements. Thus a negative window result
using that alphabet is restricted to those choices.

## Exact non-increasing normalization

For n >= 3, consider a word on n symbols with the order of the n-2
non-deleted symbols fixed, and its gaps over the two deleted symbols.

Every valid permutation window contains a non-deleted symbol. If it
intersects a gap, it uses the entire gap between its non-deleted symbols,
or a prefix or suffix at a boundary of the window. An entire internal gap
must have length at most two with distinct symbols. A boundary fragment
also has at most two distinct symbols.

Consequently keep empty, a, b, ab and ba unchanged. In any other gap,
retain the longest distinct prefix and suffix of length at most two.
They can both be realized by a word from

    empty, a, b, ab, ba, aba, bab.

If the required boundary pairs coincide, use that pair. If they are
opposites, overlap them in the alternating triple. A single required
boundary letter either fits an existing pair or extends it to an
alternating triple; two single letters can be realized in at most two
positions. This preserves every possible useful boundary fragment.
When the original gap is not in the seven-choice set, the replacement
is strictly shorter: gaps longer than three shrink; a repeated adjacent
symbol in a gap of length two or three needs at most two distinct
symbols to retain its usable boundaries (one for a constant gap).
Three alternating letters are already in the set.

Apply this independently to movable gaps only, leaving fixed gaps
outside a window unchanged. Each original valid permutation still
occurs, as all its internal gaps and participating boundary fragments
survive. The projection to the n-2 other symbols is unchanged.

This proves the seven-choice alphabet is sufficient for minimum total
length and feasibility at a total length upper bound (including
bounded-window moves under fixed outside placements). Any minimum-length
placement already lies in that alphabet. It does not cover arbitrary
nonminimal words or extra constraints on exact per-symbol counts.
An alternative-placement test at the current length is sound with this
alphabet when the current placement lies in it: an alternative outside
the alphabet either normalizes to a different feasible placement or
strictly decreases length, so it cannot normalize back to the original
placement of the full bound.

## Practical check

Use seven choices in the two-symbol model, including the two triple
choices at movable gaps. Recheck the earlier 74 completed negative windows
for the pair 5 and 7 with that alphabet; the ten capped ones remain open.
Only completed negative verdicts in the corrected model can exclude those
windows. If the larger model is too expensive, retain the five-choice
test as a heuristic and label it as restricted.

The solver-free helper `experiments/gap_move_codex/two_gap_domain.py`
implements the normalization. Run:

    python -m pytest -q tests/test_two_symbol_gap_domain.py

The tests cover all 511 binary gap words through length eight, all 9,841
ternary words through length eight for direct window preservation, and the
two published seven-symbol counterexamples. No SAT campaign was run;
no exclusion or record count changes.
