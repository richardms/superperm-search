# The band's MAP-Elites program

`mapl_band.cpp` is [`mapl.cpp`](../map_elites_long/mapl.cpp) of issue 295 with three changes for issue 334 ([docs/band_pieces.md](../../docs/band_pieces.md)):

* a candidate needs a value of at least `TG` that is a multiple of 5 (`mapl.cpp` takes exactly `TG`, or 20);
* its main path must visit `MINN` to `MAXN` 1-cycles: a window on M, which is the main path's number of 1-cycles when every loop is pure;
* `WL` pulls the choice of parents toward main paths of `MINN` 1-cycles or more.

Every candidate line also gives the main path's number of 1-cycles at its end. Build and run in a folder that holds [`perm.dat`](../map_elites_long/perm.dat) and [`graph.txt`](../map_elites_long/graph.txt):

    g++ -O3 -march=native -o mapl mapl_band.cpp
    TG=0 MINN=455 MAXN=600 MINR=88 MAXR=125 WM=.1 WO=0 DEC=.05 WN=.1 K1=1 BUILD=3 CAP=20000 TOUR=32 WL=3 QUIT=20000000 ./mapl 20000000 SEED > out.txt

`POOL=FILE` starts from the main paths in FILE (one a line) instead of a single row. Lines `W` and `H` are candidates that the program's exact search finished or left at its step cap: value, rows, route, state (1 works, -1 at the cap), steps, usable loops, edit, 1-cycles. The last line `S` counts the run. The runs of issue 334 and how their candidates were decided are in `data/band_pieces/band_pieces_summary.json` (`groups`, `mapl_runs`).
