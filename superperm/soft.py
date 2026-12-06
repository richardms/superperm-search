"""Soft letters: optimise a string by gradient descent.

Each position of a string of fixed length L holds a probability distribution
over the n symbols (a row of logits). For a window starting at position i and a
permutation p, the probability that the window spells p is the product of the
n matching letter probabilities. A permutation is "present" with probability

    present(p) = 1 - prod_i (1 - P[window i spells p])

and the loss is the sum over permutations of -log present(p). A hard string
that contains every permutation has loss 0. A temperature on the letter
softmax is lowered during the run so the letters harden; the result is rounded
to a hard string and checked with the ordinary evaluator.

This relaxation knows nothing about kernels, cycles or routes, and repeats are
as natural as anything else, so whatever it finds is not confined to the
kernel family. It is a heuristic: it can stall with a few permutations missing.
"""
from __future__ import annotations

from dataclasses import dataclass

import torch

from .perms import all_perms, parse, unparse


@dataclass
class SoftSettings:
    n: int = 7
    length: int = 5904
    batch: int = 4               # strings optimised in parallel
    steps: int = 2000
    lr: float = 0.1
    tau_start: float = 1.0       # softmax temperature at the start
    tau_end: float = 0.1         # and at the end (geometric schedule)
    init_scale: float = 0.1      # size of random logits for a from-scratch start
    init_strength: float = 3.0   # logit given to the letter of a starting string
    noise: float = 0.0           # Gumbel noise on the logits each step (0 = none)
    seed: int = 0


def missing_counts(logits: torch.Tensor, n: int) -> torch.Tensor:
    """For each string in the batch, how many permutations its hard (argmax) string lacks."""
    hard = logits.argmax(dim=-1)                                        # (B, L)
    B, L = hard.shape
    place = n ** torch.arange(n - 1, -1, -1, device=hard.device)
    windows = hard.unfold(1, n, 1)                                      # (B, L-n+1, n)
    codes = (windows * place).sum(-1)
    perm_codes = (torch.from_numpy(all_perms(n).astype("int64")).to(hard.device) * place).sum(-1)
    table = torch.zeros(n ** n, dtype=torch.long, device=hard.device)
    table[perm_codes] = torch.arange(1, len(perm_codes) + 1, device=hard.device)
    idx = table[codes]                                                  # 0 = not a permutation
    seen = torch.zeros((B, len(perm_codes) + 1), dtype=torch.bool, device=hard.device)
    seen.scatter_(1, idx, True)
    return len(perm_codes) - seen[:, 1:].sum(1)


def soft_loss(logits: torch.Tensor, perms: torch.Tensor, tau: float) -> torch.Tensor:
    """Per-string loss, shape (B,). logits: (B, L, n). perms: (n!, n) int64."""
    B, L, n = logits.shape
    logp = torch.log_softmax(logits / tau, dim=-1)                      # (B, L, n)
    windows = L - n + 1
    match = logp[:, 0:windows, perms[:, 0]]                             # (B, windows, n!)
    for j in range(1, n):
        match = match + logp[:, j:j + windows, perms[:, j]]
    # log(1 - exp(match)) summed over windows = log P[permutation absent]
    log_absent = torch.log1p(-torch.exp(match).clamp(max=1 - 1e-6)).sum(dim=1)     # (B, n!)
    present = -torch.expm1(log_absent)
    return -torch.log(present.clamp(min=1e-12)).sum(dim=1)


def optimise(settings: SoftSettings, start=None, device=None, report=None):
    """Run gradient descent. `start`: None, one string, or a list of strings (one per batch entry).

    Returns (best hard string, its missing count, final per-string missing counts).
    """
    s = settings
    device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    gen = torch.Generator(device="cpu").manual_seed(s.seed)
    perms = torch.from_numpy(all_perms(s.n).astype("int64")).to(device)
    logits = s.init_scale * torch.randn((s.batch, s.length, s.n), generator=gen)
    if start is not None:
        starts = [start] * s.batch if isinstance(start, str) else list(start)
        if len(starts) != s.batch:
            raise ValueError("need one starting string per batch entry")
        for b, text in enumerate(starts):
            sym = torch.from_numpy(parse(text, s.n).astype("int64"))
            if len(sym) != s.length:
                raise ValueError("every starting string must have the target length")
            logits[b] += s.init_strength * torch.nn.functional.one_hot(sym, s.n).float()
    logits = logits.to(device).requires_grad_(True)
    opt = torch.optim.Adam([logits], lr=s.lr)
    best_missing, best_string = None, None
    for step in range(s.steps):
        tau = s.tau_start * (s.tau_end / s.tau_start) ** (step / max(1, s.steps - 1))
        x = logits
        if s.noise:
            u = torch.rand(logits.shape, generator=gen).to(device).clamp_(1e-9, 1 - 1e-9)
            x = logits + s.noise * -torch.log(-torch.log(u))
        loss = soft_loss(x, perms, tau)
        opt.zero_grad(set_to_none=True)
        loss.sum().backward()
        opt.step()
        if step % 25 == 0 or step == s.steps - 1:
            with torch.no_grad():
                miss = missing_counts(logits, s.n)
                k = int(miss.argmin())
                if best_missing is None or int(miss[k]) < best_missing:
                    best_missing = int(miss[k])
                    best_string = unparse(logits[k].argmax(-1).cpu().numpy().astype("uint8"))
                if report:
                    report(step, tau, loss.detach().cpu().tolist(), miss.cpu().tolist())
                if best_missing == 0:
                    break
    return best_string, best_missing, missing_counts(logits.detach(), s.n).cpu().tolist()
