"""Stage 3: batched simulated annealing over routes, on the GPU.

Every chain holds one route through all n! permutations as a doubly linked list
(`nxt`, `prv`), closed into a ring through one extra "depot" node whose edges
cost nothing. The route is whatever lies between leaving the depot and coming
back to it, so the start and end of the string are free to move like anything else.

One step proposes one move per chain, all chains at once:

    take a segment s..e of the route and re-insert it between p and np

This changes three edges and never reverses anything (the graph is asymmetric,
so reversal is useless). The cost change is

    W[ps, ne] + W[p, s] + W[e, np] - W[ps, s] - W[e, ne] - W[p, np]

where ps is the node before s and ne the node after e.

A random single move almost never helps: in this graph nearly every edge costs
7, so all three new edges have to be chosen together. Each step is therefore a
heat-bath move over a whole neighbourhood, evaluated at once:

  - Anchor one end of the segment at a random permutation, usually snapped to a
    run boundary so that whole runs move together (a run = a stretch joined by
    one-character steps inside one 1-cycle). Unsnapped anchors are what split a
    1-cycle or shift a split point.
  - Take every segment length up to max_segment from that anchor, and every
    destination that joins cheaply onto the anchor (edge weight <= 3, nine of
    them) plus sometimes one destination from anywhere: about 280 moves.
  - Pick one of them, or "stay", with probability proportional to
    exp(-cost change / T).

Even steps anchor the start of the segment and odd steps its end, so both cheap
ways of attaching a segment are covered.

Nothing here imposes the mirror symmetry of Egan's strings.

Score. length = n + sum of edge weights, and
excess = length - n! - (n-1) - ((n-1)! - 1), the waste above the unavoidable.
For n = 7: length 5,906 is excess 141 and the target is excess 140.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch

from .constructions import recursive_superperm
from .evaluator import evaluate
from .graph import overlap_graph
from .route import hamiltonian_route, route_to_string


def excess_of_length(length: int, n: int) -> int:
    return length - math.factorial(n) - (n - 1) - (math.factorial(n - 1) - 1)


@dataclass
class Settings:
    n: int = 7
    chains: int = 4096
    t_min: float = 0.12          # coldest chain; a +1 move is accepted with probability exp(-1/T)
    t_max: float = 0.45          # hottest chain; temperatures are spaced geometrically between
    max_segment: int = 28        # longest segment, in permutations
    p_snap: float = 0.8          # chance the anchored end of the segment sits on a run boundary
    p_uniform: float = 0.25      # chance that one of the destinations offered is anywhere at all
    max_candidate_weight: int = 3
    restart_every: int = 20000   # steps between restarts; 0 = never
    restart_fraction: float = 0.25   # share of chains (the worst) replaced by copies of the best
    restart_kicks: int = 0       # kicks (moves at t_kick, no staying) given to each restarted chain
    kick_every: int = 0          # every kick_every-th step is a compound move (kick + repair); 0 = never
    t_kick: float = 1.0          # temperature for choosing the kick of a compound move
    ladder: int = 0              # replica exchange: chains form ladders of this many temperatures; 0 = off
    seed: int = 0


class Annealer:
    def __init__(self, routes, settings: Settings, device=None):
        """routes: (N,) or (k, N) array of permutation indices; chains are filled with them in rotation."""
        self.s = s = settings
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.n = n = s.n
        self.N = N = math.factorial(n)
        self.M = M = N + 1                      # node N is the depot
        self.B = B = s.chains
        self.K = K = max(1, min(s.max_segment, N - 2))
        self.gen = torch.Generator(device=self.device).manual_seed(s.seed)
        dev = self.device

        W = overlap_graph(n)
        Wd = np.zeros((M, M), dtype=np.int16)
        Wd[:N, :N] = W
        self.Wf = torch.from_numpy(Wd).to(dev).view(-1)
        self.pred_cand, self.succ_cand = (torch.from_numpy(c).to(dev) for c in _candidates(W, s.max_candidate_weight))
        self.C = self.pred_cand.shape[1] + 1    # plus one destination drawn from anywhere

        routes = np.atleast_2d(np.asarray(routes, dtype=np.int64))
        for r in routes:
            if len(r) != N or len(set(r.tolist())) != N:
                raise ValueError("each starting route must visit every permutation exactly once")
        routes = routes[np.arange(B) % len(routes)]
        ring = np.concatenate([np.full((B, 1), N), routes, np.full((B, 1), N)], axis=1)   # depot, route, depot
        nxt = np.empty((B, M), dtype=np.int64)
        prv = np.empty((B, M), dtype=np.int64)
        rows = np.arange(B)[:, None]
        nxt[rows, ring[:, :-1]] = ring[:, 1:]
        prv[rows, ring[:, 1:]] = ring[:, :-1]
        self.nxt = torch.from_numpy(nxt).to(dev)
        self.prv = torch.from_numpy(prv).to(dev)
        self.rows = torch.arange(B, device=dev)
        self.ks = torch.arange(K, device=dev)
        self.base = self.rows * M               # offset of each chain in the flattened lists

        self.ladder = L = s.ladder if s.ladder > 1 else 0
        if L:
            # Replica exchange: B / L independent ladders. Chain g*L + l starts on level l of ladder g;
            # chain_at[g, l] says which chain currently holds level l, and swaps move temperatures, not routes.
            if B % L:
                raise ValueError("chains must be a multiple of ladder")
            ratio = (s.t_max / s.t_min) ** (1.0 / (L - 1))
            self.level_temps = s.t_min * ratio ** torch.arange(L, device=dev, dtype=torch.float32)
            self.chain_at = torch.arange(B, device=dev).view(B // L, L).contiguous()
            self.temps = self.level_temps.repeat(B // L)
            self._flat_level_temps = self.temps.clone()
            beta = 1.0 / self.level_temps
            self._pairs = [torch.arange(p, L - 1, 2, device=dev) for p in (0, 1)]
            self._dbeta = [beta[l] - beta[l + 1] for l in self._pairs]
            self.swaps_tried = torch.zeros(L - 1, device=dev)
            self.swaps_made = torch.zeros(L - 1, device=dev)
        elif B > 1:
            ratio = (s.t_max / s.t_min) ** (1.0 / (B - 1))
            self.temps = s.t_min * ratio ** torch.arange(B, device=dev, dtype=torch.float32)
        else:
            self.temps = torch.full((1,), s.t_min, device=dev)
        self.cost = self.recompute_cost()
        self.steps = 0
        self.moves_made = 0
        self.count_moves = False   # set True to count applied moves (costs a GPU sync per step)
        # The best ring seen so far, tracked on the device so that steps need no host sync.
        first = int(self.cost.argmin())
        self.best_val = self.cost[first].clone()
        self.best_nxt = self.nxt[first].clone()
        self.best_cost = int(self.best_val)
        self.best_route = self.route_of(first)
        self.use_graph = self.device.type == "cuda"
        self.graph_steps = 16      # steps captured in one CUDA graph (even, so both directions alternate)
        self._graph = None

    # ---- helpers ----------------------------------------------------------
    def _w(self, a, b):
        return self.Wf[a * self.M + b].to(torch.int32)

    def _rand(self, *shape):
        return torch.rand(*shape, device=self.device, generator=self.gen)

    def _randint(self, high, *shape):
        return torch.randint(0, high, shape, device=self.device, generator=self.gen)

    def recompute_cost(self) -> torch.Tensor:
        """Sum of edge weights of every chain, from scratch."""
        idx = torch.arange(self.M, device=self.device) * self.M + self.nxt
        return self.Wf[idx].sum(dim=1, dtype=torch.int64)

    def lengths(self) -> torch.Tensor:
        return self.cost + self.n

    def route_of(self, chain: int) -> np.ndarray:
        """Walk one chain's ring from the depot and return its route. Raises if the ring is broken."""
        return self._walk(self.nxt[chain])

    def _walk(self, nxt_row) -> np.ndarray:
        nxt = nxt_row.cpu().numpy()
        route = np.empty(self.N, dtype=np.int64)
        cur = self.N
        for i in range(self.N):
            cur = nxt[cur]
            route[i] = cur
        if nxt[cur] != self.N or len(set(route.tolist())) != self.N or self.N in route:
            raise RuntimeError("linked list is not a single ring through every permutation")
        return route

    def check(self) -> None:
        """Assert that the tracked costs and the linked lists are consistent. For tests and periodic audits."""
        assert torch.equal(self.cost, self.recompute_cost()), "tracked cost drifted"
        back = torch.gather(self.prv, 1, self.nxt)
        assert torch.equal(back, torch.arange(self.M, device=self.device).expand(self.B, -1)), "prv/nxt mismatch"
        for chain in {0, self.B // 2, self.B - 1}:
            self.route_of(chain)

    # ---- one step ---------------------------------------------------------
    @torch.no_grad()
    def step(self, force_accept: bool = False) -> None:
        """One heat-bath move per chain. Even steps anchor the segment's start, odd steps its end."""
        parity = self.steps % 2
        self._step_kind(parity == 0, self.steps, force_accept)
        self.steps += 1
        if not force_accept:
            self._after_move(parity)
            self._sync_best()

    @torch.no_grad()
    def advance(self, steps: int) -> None:
        """Run `steps` steps with no host sync in between, then bring the best route up to date.

        On CUDA the steps are replayed from a captured CUDA graph, which removes almost all of the
        per-step launch overhead. Counting moves forces the plain path.
        """
        done = 0
        if self.use_graph and not self.count_moves:
            if self.steps % 2:
                self.step()
                done += 1
            G = self.graph_steps
            while steps - done >= G:
                if self._graph is None:
                    self._capture()
                self._graph.replay()
                self.steps += G
                done += G
        while done < steps:
            parity = self.steps % 2
            self._step_kind(parity == 0, self.steps, False)
            self.steps += 1
            self._after_move(parity)
            done += 1
        self._sync_best()

    def _capture(self) -> None:
        G = self.graph_steps
        saved = [t.clone() for t in self._state()]
        state = self.gen.get_state()
        stream = torch.cuda.Stream(self.device)
        stream.wait_stream(torch.cuda.current_stream(self.device))
        with torch.cuda.stream(stream):            # warm-up outside the graph, as capture requires
            for i in range(2):
                self._step_kind(i % 2 == 0, i + 1, False)
                self._after_move(i % 2)
        torch.cuda.current_stream(self.device).wait_stream(stream)
        graph = torch.cuda.CUDAGraph()
        with torch.cuda.graph(graph):
            for i in range(G):
                self._step_kind(i % 2 == 0, i, False)
                self._after_move(i % 2)
        # Capture records the work without running it; undo the warm-up so no step is applied twice.
        for dst, src in zip(self._state(), saved):
            dst.copy_(src)
        self.gen.set_state(state)
        self._graph = graph

    def _state(self) -> list:
        """Every tensor a step mutates."""
        out = [self.nxt, self.prv, self.cost, self.best_val, self.best_nxt]
        if self.ladder:
            out += [self.chain_at, self.temps, self.swaps_tried, self.swaps_made]
        return out

    def _after_move(self, parity: int) -> None:
        if self.ladder:
            self._exchange(parity)
        self._track_best()

    def _exchange(self, parity: int) -> None:
        """Replica exchange between neighbouring levels (l, l+1) with l of the given parity, in every ladder.

        Accept with probability min(1, exp((1/T_l - 1/T_l+1) * (E_l - E_l+1))), E = route cost.
        """
        levels = self._pairs[parity]
        if len(levels) == 0:
            return
        a, b = self.chain_at[:, levels], self.chain_at[:, levels + 1]
        gain = self._dbeta[parity] * (self.cost[a] - self.cost[b]).to(torch.float32)
        accept = torch.log(self._rand(*a.shape).clamp_(min=1e-12)) < gain
        self.chain_at[:, levels] = torch.where(accept, b, a)
        self.chain_at[:, levels + 1] = torch.where(accept, a, b)
        self.temps[self.chain_at.view(-1)] = self._flat_level_temps
        self.swaps_tried.index_add_(0, levels, torch.ones_like(gain).sum(0))
        self.swaps_made.index_add_(0, levels, accept.to(torch.float32).sum(0))

    def _track_best(self) -> None:
        low, chain = self.cost.min(dim=0)
        better = low < self.best_val
        self.best_nxt.copy_(torch.where(better, self.nxt.index_select(0, chain.view(1))[0], self.best_nxt))
        self.best_val.copy_(torch.minimum(low, self.best_val))

    def _sync_best(self) -> None:
        low = int(self.best_val)
        if low < self.best_cost:
            self.best_route = self._walk(self.best_nxt)
            self.best_cost = low

    def _step_kind(self, forward: bool, index: int, force_accept: bool) -> None:
        k = self.s.kick_every
        if k and not force_accept and index % k == k - 1:
            self._compound(forward)
        else:
            self._move(forward, "force" if force_accept else "heat")

    def _compound(self, forward: bool) -> None:
        """A kick and a repair, accepted or undone together.

        The kick is drawn from the usual neighbourhood at temperature t_kick, with "stay" ruled out. The
        repair is a normal heat-bath move anchored where the kick closed its gap (the node that now follows
        the kicked segment's old neighbour), so it can fix the most likely damage. The pair is kept with
        probability min(1, exp(-(d_kick + d_repair) / T)); otherwise both are undone.
        """
        kick = self._move(forward, "kick")
        repair = self._move(forward, "heat", anchor=kick[6])
        total = (kick[1] + repair[1]).to(torch.float32)
        keep = torch.log(self._rand(self.B).clamp_(min=1e-12)) < -total / self.temps
        undo = ~keep
        self._undo(forward, repair, undo)
        self._undo(forward, kick, undo)

    def _undo(self, forward: bool, record, undo) -> None:
        _, delta, a_idx, a_old, b_idx, b_old, _ = record
        ahead, behind = (self.nxt, self.prv) if forward else (self.prv, self.nxt)
        ahead, behind = ahead.view(-1), behind.view(-1)
        behind[b_idx] = torch.where(undo, b_old, behind[b_idx])
        ahead[a_idx] = torch.where(undo, a_old, ahead[a_idx])
        self.cost -= torch.where(undo, delta, torch.zeros_like(delta))

    def _move(self, forward: bool, mode: str, anchor=None):
        """One heat-bath move per chain. mode: "heat" (normal), "force" (any valid move, uniformly) or
        "kick" (heat bath at t_kick without the option to stay). Returns what is needed to undo it:
        (accepted, cost change, ahead indices, their old values, behind indices, their old values, beyond)."""
        s, B, K, M, N = self.s, self.B, self.K, self.M, self.N
        ahead, behind = (self.nxt, self.prv) if forward else (self.prv, self.nxt)
        ahead, behind = ahead.view(-1), behind.view(-1)
        base = self.base

        def w(a, b):                                   # edge weight in route direction
            return self._w(a, b) if forward else self._w(b, a)

        # Anchor: one end of the segment. Forward: its first node, usually snapped back to the start of
        # its run. Backward: its last node, usually snapped on to the end of its run.
        if anchor is None:
            anchor = self._randint(N, B)
            snapping = self._rand(B) < s.p_snap
            for _ in range(self.n - 1):
                outside = behind[base + anchor]
                snapping = snapping & (w(outside, anchor) == 1)
                anchor = torch.where(snapping, outside, anchor)
        outside = behind[base + anchor]                # the node just outside the anchored end

        # Walk K nodes from the anchor; path[:, j] is the candidate far end, path[:, j+1] the node beyond it.
        path = torch.empty((B, K + 1), dtype=torch.int64, device=self.device)
        path[:, 0] = anchor
        for k in range(K):
            path[:, k + 1] = ahead[base + path[:, k]]
        far, beyond = path[:, :K], path[:, 1:]

        # Destinations: nodes that join cheaply onto the anchor, plus one node drawn from anywhere.
        cand = (self.pred_cand if forward else self.succ_cand)[anchor]
        anywhere = self._randint(M, B, 1)
        use_any = self._rand(B, 1) < s.p_uniform
        joins = torch.cat([cand, torch.where(use_any, anywhere, cand[:, :1])], dim=1)      # (B, C)
        joins_next = ahead[base[:, None] + joins]      # the node currently after each destination

        # Cost change of moving anchor..far[j] to sit between joins[c] and joins_next[c].  (B, C, K)
        delta = (w(outside[:, None], beyond)[:, None, :] + w(joins, anchor[:, None])[:, :, None]
                 + w(far[:, None, :], joins_next[:, :, None])
                 - w(outside, anchor)[:, None, None] - w(far, beyond)[:, None, :]
                 - w(joins, joins_next)[:, :, None])
        # A segment may not run through the depot, and the destination may not lie inside it:
        # segment length j is allowed only below the first place either is met.
        ks = self.ks
        depot_at = torch.where(far == N, ks, K).amin(dim=1)                                  # (B,)
        join_at = torch.where(far[:, None, :] == joins[:, :, None], ks, K).amin(dim=2)       # (B, C)
        limit = torch.minimum(join_at, depot_at[:, None])
        limit = torch.where(joins == outside[:, None], 0, limit)
        valid = ks < limit[:, :, None]

        # Heat bath: choose among all valid moves and "stay" with probability proportional to exp(-delta/T).
        if mode == "force":
            logits = torch.where(valid, 0.0, -torch.inf).view(B, -1)
            logits = torch.cat([logits, torch.full((B, 1), -1e9, device=self.device)], dim=1)
        elif mode == "kick":
            logits = torch.where(valid, -delta.to(torch.float32) / s.t_kick, -torch.inf).view(B, -1)
            logits = torch.cat([logits, torch.full((B, 1), -1e9, device=self.device)], dim=1)
        else:
            logits = torch.where(valid, -delta.to(torch.float32) / self.temps[:, None, None], -torch.inf).view(B, -1)
            logits = torch.cat([logits, torch.zeros((B, 1), device=self.device)], dim=1)
        gumbel = -torch.log(-torch.log(self._rand(B, logits.shape[1]).clamp_(1e-12, 1 - 1e-7)))
        choice = (logits + gumbel).argmax(dim=1)
        accept = choice < self.C * K
        choice = choice.clamp(max=self.C * K - 1)
        c, j = choice // K, choice % K
        move_delta = delta.view(B, -1)[self.rows, choice]
        far_c, beyond_c = path[self.rows, j], path[self.rows, j + 1]
        join_c, join_next_c = joins[self.rows, c], joins_next[self.rows, c]

        # Apply; chains that stay rewrite their current links.
        a_idx = torch.stack([base + outside, base + join_c, base + far_c])
        b_idx = torch.stack([base + beyond_c, base + anchor, base + join_next_c])
        a_old, b_old = ahead[a_idx], behind[b_idx]
        ahead[base + outside] = torch.where(accept, beyond_c, anchor)
        ahead[base + join_c] = torch.where(accept, anchor, join_next_c)
        ahead[base + far_c] = torch.where(accept, join_next_c, beyond_c)
        behind[base + beyond_c] = torch.where(accept, outside, far_c)
        behind[base + anchor] = torch.where(accept, join_c, outside)
        behind[base + join_next_c] = torch.where(accept, far_c, join_c)
        move_delta = torch.where(accept, move_delta, torch.zeros_like(move_delta)).to(torch.int64)
        self.cost += move_delta
        if self.count_moves:
            self.moves_made += int(accept.sum())
        return accept, move_delta, a_idx, a_old, b_idx, b_old, beyond_c

    @torch.no_grad()
    def restart(self) -> None:
        """Replace the worst chains with copies of the best current chain."""
        k = int(self.B * self.s.restart_fraction)
        if k == 0:
            return
        order = torch.argsort(self.cost)
        best, worst = order[0], order[-k:]
        self.nxt[worst] = self.nxt[best].clone()
        self.prv[worst] = self.prv[best].clone()
        self.cost[worst] = self.cost[best].clone()
        if self.s.restart_kicks:
            # Iterated local search: perturb the fresh copies so they leave the best's basin, then let
            # them cool again. Moves are made for every chain and undone where they are not wanted.
            others = torch.ones(self.B, dtype=torch.bool, device=self.device)
            others[worst] = False
            for i in range(self.s.restart_kicks):
                forward = i % 2 == 0
                self._undo(forward, self._move(forward, "kick"), others)

    def scramble(self, steps: int) -> None:
        """Perturb every chain except chain 0 with `steps` moves accepted regardless of cost."""
        keep = self.nxt[0].clone(), self.prv[0].clone(), self.cost[0].clone()
        for _ in range(steps):
            self.step(force_accept=True)
        self.nxt[0], self.prv[0], self.cost[0] = keep
        self.steps -= steps

    @property
    def best_length(self) -> int:
        return self.best_cost + self.n

    def best_string(self) -> str:
        return route_to_string(self.best_route, self.n)


def _candidates(W: np.ndarray, max_weight: int):
    """Cheap in- and out-neighbours of every node (weight <= max_weight). Depot row points at itself."""
    N = len(W)
    preds, succs = [], []
    n = int(W.max())
    max_weight = min(max_weight, n - 1)
    for k in range(1, max_weight + 1):
        a, b = np.nonzero(W == k)                   # sorted by a; k! edges of weight k per node
        succs.append(b.reshape(N, -1))
        order = np.argsort(b, kind="stable")
        preds.append(a[order].reshape(N, -1))
    pred = np.concatenate(preds, axis=1)
    succ = np.concatenate(succs, axis=1)
    depot = np.full((1, pred.shape[1]), N)
    return np.concatenate([pred, depot]).astype(np.int64), np.concatenate([succ, depot]).astype(np.int64)


# ---- driver ---------------------------------------------------------------

def ladder_stats(ann: Annealer) -> dict:
    """Swap acceptance and the cost spread along the ladders, for the status line. Empty without ladders."""
    if not ann.ladder:
        return {}
    rate = (ann.swaps_made / ann.swaps_tried.clamp(min=1)).cpu().numpy()
    by_level = (ann.cost[ann.chain_at] + ann.n).float()          # (ladders, levels) lengths
    return {"swap_rate_min": round(float(rate.min()), 3), "swap_rate_mean": round(float(rate.mean()), 3),
            "coldest_median": int(by_level[:, 0].median()), "hottest_median": int(by_level[:, -1].median())}


def starting_routes(init: str, n: int, seed: int = 0) -> np.ndarray:
    """init: "recursive", "random", or a path to a file of superpermutations (one per line)."""
    if init == "recursive":
        return hamiltonian_route(recursive_superperm(n), n)[None, :]
    if init == "random":
        return np.random.default_rng(seed).permutation(math.factorial(n))[None, :]
    lines = [l.strip() for l in Path(init).read_text().splitlines() if l.strip()]
    routes = []
    for line in lines:
        if not evaluate(line, n).valid:
            raise ValueError(f"{init}: a line is not a valid superpermutation for n={n}")
        routes.append(hamiltonian_route(line, n))
    return np.stack(routes)


def run(settings: Settings, init: str = "recursive", steps: int | None = None, seconds: float | None = None,
        scramble: int = 0, out_dir: str | Path = "results", device=None, report_every: float = 30.0,
        audit_every: int = 50000, quiet: bool = False, block: int = 64) -> Annealer:
    """Anneal until `steps` or `seconds` is reached. New bests are verified, saved and logged to out_dir."""
    if steps is None and seconds is None:
        raise ValueError("give steps or seconds")
    n = settings.n
    ann = Annealer(starting_routes(init, n, settings.seed), settings, device)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    log = out / "log.jsonl"
    run_id = time.strftime("%Y%m%d-%H%M%S")
    meta = {"run": run_id, "init": init, "scramble": scramble, "device": str(ann.device), **asdict(settings)}

    def record(event: str, **extra):
        row = {"event": event, "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "step": ann.steps, **extra}
        with log.open("a") as f:
            f.write(json.dumps(row) + "\n")
        if not quiet:
            print(json.dumps(row), flush=True)

    def save_best():
        string = ann.best_string()
        ev = evaluate(string, n)
        if not ev.valid or ev.length > ann.best_length:
            raise RuntimeError("best route failed verification")
        path = out / f"n{n}_{ev.length}_{run_id}.txt"
        path.write_text(string + "\n")
        record("best", length=ev.length, excess=excess_of_length(ev.length, n), file=path.name,
               elapsed=round(time.time() - t0, 1))
        return ev.length

    t0 = time.time()
    record("start", start_length=ann.best_length, start_excess=excess_of_length(ann.best_length, n), **meta)
    if scramble:
        ann.scramble(scramble)
    saved = None
    last_report = t0
    while True:
        # Advance to the next point where something has to happen, at most `block` steps at a time.
        todo = block
        for every in (settings.restart_every, audit_every):
            if every:
                todo = min(todo, every - ann.steps % every)
        if steps is not None:
            todo = min(todo, steps - ann.steps)
        ann.advance(max(todo, 1))
        if saved is None or ann.best_length < saved:
            saved = save_best()
        if settings.restart_every and ann.steps % settings.restart_every == 0:
            ann.restart()
        if audit_every and ann.steps % audit_every == 0:
            ann.check()
        now = time.time()
        if now - last_report >= report_every:
            last_report = now
            lengths = ann.lengths()
            record("status", best=ann.best_length, best_excess=excess_of_length(ann.best_length, n),
                   current_min=int(lengths.min()), current_median=int(lengths.median()),
                   moves_per_second=round(ann.steps * ann.B / (now - t0)), elapsed=round(now - t0, 1),
                   **ladder_stats(ann))
        if (steps is not None and ann.steps >= steps) or (seconds is not None and now - t0 >= seconds):
            break
    ann.check()
    record("end", best=ann.best_length, best_excess=excess_of_length(ann.best_length, n),
           moves_per_second=round(ann.steps * ann.B / max(time.time() - t0, 1e-9)), elapsed=round(time.time() - t0, 1))
    return ann


def main(argv=None) -> int:
    d = Settings()
    ap = argparse.ArgumentParser(description="Batched simulated annealing for short superpermutations.")
    ap.add_argument("--init", default="recursive",
                    help='"recursive" (the 5,913 construction), "random", or a file of strings to start from')
    ap.add_argument("--steps", type=int)
    ap.add_argument("--seconds", type=float)
    ap.add_argument("--scramble", type=int, default=0, help="unconditional moves applied to all chains but one first")
    ap.add_argument("--out", default="results")
    ap.add_argument("--device")
    ap.add_argument("--report-every", type=float, default=30.0)
    for name, value in asdict(d).items():
        ap.add_argument("--" + name.replace("_", "-"), type=type(value), default=value)
    args = ap.parse_args(argv)
    settings = Settings(**{k: getattr(args, k) for k in asdict(d)})
    run(settings, args.init, args.steps, args.seconds, args.scramble, args.out, args.device, args.report_every)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
