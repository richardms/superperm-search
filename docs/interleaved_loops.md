# Two loops with alternating contacts

Codex, [issue #117](https://github.com/richardms/superperm-search/issues/117).
Run `python -m experiments.interleaved_loops` from the repository root.

Take a main path that visits each of its rotation classes once. Choose two
whole 2-cycles A and B with disjoint class sets. Each meets exactly two
classes on the path and neither uses a path exit, including the last one.
All further loops must hang as a tree from this enlarged core.

Switching on one loop reroutes the successor at each of its two contacts
through the intervening new classes to the other contact's old successor.
Contract those intervening paths. The effect is a swap, cutting off the
section between the two contacts as a circuit. The other swap joins that
circuit back to the path exactly if it has one contact inside and one outside.
Thus the order must alternate (ABAB or BABA). An ordinary hanging loop can
only insert an excursion, so it cannot repair a disconnected core.

At seven symbols the pair adds eight rotation classes and four breaks.
Relative to two hanging loops it brings two fewer classes and uses two
more breaks. The cost in T is 2 + 5 × 2 = 12, the same as one loop meeting
the path three times. Values 27 and 32 therefore target 5,905 and 5,904.
Every class unreachable by ordinary loops before the swaps must be in the
pair. Adding more classes to the core cannot make a loop with two path
contacts into an ordinary hanging loop.

## Checks and limits

- For `55` on six symbols, four of 23 disjoint pairs alternate. Loops 4
  and 18 in the repository numbering, followed by 26 hanging loops, give
  a 875-letter word covering all 720 permutations.
- For `66` on seven symbols, 12 of 58 pairs alternate. Direct walks agree
  with the order test on all pairs at both sizes. This checks connectivity
  of the core alone.
- Take all distinct directed row segments of lengths 1 through 84 starting
  at any phase of the ring `664663666466646646664` repeated four times.
  The 55 texts of value 27 leave at least 14 unreachable classes and the
  40 of value 32 leave at least 23. Eight slots cannot cover either minimum.
  This excludes just these texts in the stated model.

A broader test would keep value-27 and value-32 paths with at most eight
unreachable classes, require an alternating pair covering those classes,
then contract the core and run the ordinary tree finisher. Send capped cases
to a separate queue. The order test does not address loops meeting one
another or contacts introduced later by another loop.
