# How the route training set was built

The data and its description are in [docs/route_training_set.md](../../docs/route_training_set.md). These scripts read search logs from the project's shared folder (`where.py`), so they run only where that folder is present. `check_set.py` needs nothing but the finished files. Needs numpy, numba and ortools.

Run from an empty folder with `PYTHONPATH` set to this one:

1. `solve6.py 8 20 1`, `solve6.py 4 20 1`, `solve6.py 0 9 4`, `samp6.py 0 12 6000`: list and settle the n=6 kernels.
2. `n7k.py`: settle the n=7 kernels of the earlier searches again.
3. Copy `cloud/{short,ten,thirteen,free,day23}/out` to `lists/<name>/out`. `comps.py` reads every main path. `mains.py pick`, then `mains.py bound K 4` for K = 0 to 3.
4. `dec6.py`, `dec7.py`: read the known strings as routes and loops.
5. `build1.py all`: one table of kernels. `msplit.py`: split of the main paths.
6. `final.py OUT`: families, held-out sets, gaps, files. About 8 minutes.

`tgap.py` tests the gap filler against the complete n=6 list. `leak.py` holds the overlap rule.
