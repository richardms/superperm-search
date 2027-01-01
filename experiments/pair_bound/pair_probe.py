"""Read only archived profile tables and fixed illustrative words. No Stage 8 runner."""
from pathlib import Path
import argparse
import csv
import gzip
import hashlib
from itertools import permutations
import json
import os
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def join(p, code):
    q = p[len(code):] + ''.join(p[int(i)-1] for i in code)
    return q[-1] + q[:-1]


def ring(p):
    i = p.index('1')
    return p[i:] + p[:i]


def row(p, length):
    for i in range(length):
        if i:
            p = p[0] + p[2:] + p[1]
        yield p


def trace(text, start='1234567'):
    pieces = re.findall(r'([1-6])(?:\[([123]+)\])?', text)
    assert ''.join(x + ('['+j+']' if j else '') for x,j in pieces) == text
    p = start
    hits = []
    for x, j in pieces:
        assert not j or j in ('321', '312', '231', '213', '132')
        for w in row(p, int(x)):
            hits.append(ring(w))
        p = join(w, j or '321')
    assert len(hits) == len(set(hits))
    return len(pieces), frozenset(hits), p


def geometry():
    circles, supports = {}, set()
    for v in permutations('1234567'):
        p = ''.join(v)
        c = tuple(map(ring,row(p,6)))
        circles.setdefault(frozenset(c), c)
        _, s, last = trace('66666', p)
        assert last == p and len(s) == 30
        supports.add(tuple(sorted(s)))
    assert len(circles) == 840 and len(supports) == 504
    return list(circles.values()), sorted(supports)


def catalogue():
    folder = ROOT / 'experiments/open_pairs'
    data = ROOT / 'data/open_pairs/mains.tsv.gz'
    choices = ROOT / 'docs/n7_restrictions/mixed_options.csv'
    with gzip.open(data,'rt') as stream:
        table = {a['pair']: a for a in csv.DictReader(stream, delimiter='\t')}
    cases = {}
    for line in (folder/'open87.txt').read_text().splitlines():
        r, marks, j, g = map(int,line.split())
        assert 3*marks-16*r == g and 8*marks-43*r == j
        if r <= 36:
            cases[f'{r}:{marks}'] = []
    masks = {k:(int(a),b) for k,a,b in (line.split() for line in
             (folder/'options.txt').read_text().splitlines() if line.strip())}
    for a in csv.DictReader(choices.read_text().splitlines()):
        if a['stage'] != '8' or int(a['r']) > 36:
            continue
        r, g, t, y, b, h = [int(a[key]) for key in
             ('r','G','companion_rows','companion_excess','pure_loops','companion_holes')]
        assert (g+16*r)%3 == 0 and r+t+y+b==97 and y in (0,1)
        m = (g+16*r)//3
        assert m+203+5*b+6*t-h-1 == 720
        cases[f'{r}:{m}'].append((y,b))
    assert len(cases)==38 and sum(map(len,cases.values()))==198
    for k, options in cases.items():
        b0 = {b for y,b in options if not y}
        b1 = {b for y,b in options if y}
        assert len(options)==len(b0)+len(b1) and b1 <= b0 and 0 in b0
        assert masks[k] == (sum(1<<b for b in b0), 'four' if b1 else '-')
    return cases, table


def masks(main, circles, supports, components):
    label = {x:i for i,c in enumerate(components) for x in c}
    def fits(s):
        seen = [label[x] for x in s if x in label]
        return len(set(seen)) == len(seen)
    free = sorted(set().union(*circles)-main)
    ids = {v:i for i,v in enumerate(free)}
    def project(c):
        return tuple(sorted(ids[x] for x in c if x in ids))
    whole = [project(c) for c in circles]
    proper, loops = set(), []
    for c in circles:
        if fits(c):
            loops.append(project(c))
            proper.add(project(c))
            continue
        # For each start take the longest possible row before hitting a component twice.
        for i in range(6):
            a = []
            seen = set()
            for v in c[i:]+c[:i]:
                if v in label:
                    if label[v] in seen:
                        break
                    seen.add(label[v])
                a.append(v)
            if (p := project(a)):
                proper.add(p)
    paid = [project(s) for s in supports if fits(s)]
    assert len(free)+len(main)==720
    return free, [e for e in whole if e], sorted(proper), paid, loops


def evaluate(q, r, options, base, rows, supports, loops, left):
    def mass(s):
        return sum(q[c] for c in s)
    def debit(s,n):
        return mass(s) - (min(q[c] for c in s) if len(s)==n else 0)
    assert q and all(type(x) is int and x >= 0 for x in q)
    total = sum(q)
    old = sum(sorted(map(mass,supports),reverse=True)[:left])
    new = sum(sorted((debit(s,30) for s in supports),reverse=True)[:left])
    Q0 = max(map(mass,base))
    Q = max(map(mass,rows))
    L = max((debit(s,6) for s in loops),default=0)
    assert Q0>=Q>=L and old>=new
    before = [old+(97-r)*Q0-total for y,b in options]
    after = [new+(97-r-y-b)*Q+b*L-total for y,b in options]
    assert all(a<=b for a,b in zip(after,before))
    return dict(total=total, old=old, new=new, circle=Q0, row=Q, loop=L,
                before=before, after=after)


def propose(n, edges, pieces, left):
    exe = HERE / ('pair_probe.exe' if os.name=='nt' else 'pair_probe')
    lines = [f"{n} {len(edges)} {len(pieces)} 2500 {left}"]
    lines += [f"{len(e)} " + " ".join(map(str,e)) for e in edges+pieces]
    q = list(map(int,subprocess.check_output([str(exe)],input='\n'.join(lines)+'\n',
                                            text=True,timeout=20).split()))
    assert len(q)==n and max(q)>0
    return q


def examples(classes, supports):
    # One deterministic sequence of legal contractions, never an enumeration.
    comps = [classes]
    yield 0, comps
    for i in range(1,7):
        for s in supports:
            if all(len(c.intersection(s))<=1 for c in comps):
                hit = [c for c in comps if c.intersection(s)]
                comps = [c for c in comps if c not in hit]+[frozenset(s).union(*hit)]
                break
        else:
            return
        if i%2==0:
            yield i, comps


def count_triples(comps, pool, left=3):
    """Control for the five candidates remaining on one example only."""
    if left == 0:
        return 1
    n = 0
    for i, s in enumerate(pool):
        if any(len(c.intersection(s)) > 1 for c in comps):
            continue
        merged = frozenset(s).union(*(c for c in comps if c.intersection(s)))
        next_comps = [c for c in comps if not c.intersection(s)] + [merged]
        n += count_triples(next_comps, pool[i+1:], left-1)
    return n


def verify():
    cases, table = catalogue()
    fixtures = json.loads((HERE/'fixtures38.json').read_bytes())
    assert set(cases) == set(fixtures)
    counts = [sum(int(table[k]['mains']) for k in cases for y,b in cases[k] if y == value)
              for value in (0, 1)]
    assert counts == [55403, 13094]
    assert sum(int(table[k]['mains']) for k in cases) == 35897
    assert sum(1 for v in cases.values() for y,b in v if y) == 79
    for key, word in fixtures.items():
        r, m = map(int, key.split(':'))
        n, classes, _ = trace(word)
        assert (n, len(classes)) == (r, m)
        if table[key]['mains'] == '1':
            digest = hashlib.sha256((key+' '+word+'\n').encode()).hexdigest()
            assert digest == table[key]['sha256_of_sorted_lines']

    circles, supports = geometry()
    key = '36:196'
    comps = dict(examples(trace(fixtures[key])[1], supports))[4]
    free, base, rows, paid, loops = masks(frozenset().union(*comps), circles, supports, comps)
    pool = [s for s in supports if all(len(c.intersection(s)) <= 1 for c in comps)]
    assert len(pool) == len(paid) == 5 and count_triples(comps, pool) == 7
    prices = json.loads((HERE/'witness.json').read_bytes())
    assert len(prices['prices']) == len(prices['control']) == len(free)
    def check(q):
        return evaluate(q, 36, cases[key], base, rows, paid, loops, 3)
    a, b = check(prices['prices']), check(prices['control'])
    assert a['before'] == [11858837]*3 and a['after'] == [-901631]*3
    assert b['before'] == [-900631]*3
    print('38 pairs, 198 options, 35897 mains, 68497 main/option combinations')
    print('36:196 with four supports fixed, seven compatible triples, margins',
          a['after'], 'separate control', b['before'])
    return cases, fixtures, circles, supports


def trial(cases, fixtures, circles, supports):
    # Float proposals give no exclusions. Check every margin as an integer.
    totals = {depth: [0]*5 for depth in (0, 2, 4, 6)}
    for key, options in cases.items():
        r, classes, _ = trace(fixtures[key])
        for i, comps in examples(classes, supports):
            free, base, rows, paid, loops = masks(frozenset().union(*comps), circles, supports, comps)
            assert len(paid) >= 7-i
            margins = []
            for edges in (rows, base):
                q = propose(len(free), edges, paid, 7-i)
                margins.append(evaluate(q, r, options, base, rows, paid, loops, 7-i))
            a, b = margins
            for old, new, ctrl in zip(a['before'], a['after'], b['before']):
                for j, event in enumerate((True, new < old, old < 0, new < 0, ctrl < 0)):
                    totals[i][j] += event
    print('fixed options improved base_negative new_negative retuned_base_negative')
    for i, counts in totals.items():
        assert counts[0] == 198
        print(i, *counts)
    return totals


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--propose', action='store_true', help='also try new weights using the native helper')
    args = parser.parse_args()
    verified = verify()
    if args.propose:
        trial(*verified)
