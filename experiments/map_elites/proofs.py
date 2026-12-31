"""Independent forced-loop proofs after contracting the already connected main path."""

from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
import verify as v


def explain(mark, ban):
    # Contract the path to one supervertex. A new hyperedge must meet six
    # different components or it closes a cycle. The only possible edge out
    # of a remaining component is mandatory in every connected completion.
    comp = [-1 if i in mark else i for i in range(720)]
    steps = []
    while len(set(comp)) > 1:
        choices = {c: [] for c in set(comp)}
        for q, arc in enumerate(v.arcs):
            if q in ban:
                continue
            parts = {comp[c] for c in arc}
            if len(parts) == 6:
                for c in parts:
                    choices[c].append(q)
        chosen = min(choices, key=lambda c: (len(choices[c]), c))
        if len(choices[chosen]) > 1:
            return dict(status="undecided", steps=steps)
        vertices = [i for i, c in enumerate(comp) if c == chosen]
        if not choices[chosen]:
            return dict(status="disconnected", steps=steps, isolated=vertices)
        edge = choices[chosen][0]
        steps.append(dict(component=vertices, forced=edge))
        group = {comp[i] for i in v.arcs[edge]}
        for i, c in enumerate(comp):
            if c in group:
                comp[i] = min(group)
    return dict(status="connected", steps=steps)
