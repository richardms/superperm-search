#!/bin/bash
# Four chains at a fixed low temperature from known strings, keeping every different tour within a margin of
# the start (the runs of 23 December).  Build tsp first.  FIVEFOLD is a file with the five-fold 5,909 of
# data/sym_chains/symmetric_strings.jsonl.
cd "$(dirname "$0")" && mkdir -p hv
SECS=${1:-480}
FIVEFOLD=${2:-hv/s5909.txt}
R=../../data
./tsp 7 201 $SECS 0.25 0.25 hv/h5905 $R/n7_5905_rebuilt_from_teodorescu_kernel.txt 3 > hv/h5905.out 2>&1 &
./tsp 7 202 $SECS 0.30 0.30 hv/h5906 $R/egan_7_5906.txt 3 > hv/h5906.out 2>&1 &
./tsp 7 203 $SECS 0.30 0.30 hv/h5907 $R/known/5907-jupiter.txt 3 > hv/h5907.out 2>&1 &
./tsp 7 204 $SECS 0.30 0.30 hv/h5909 $FIVEFOLD 1 > hv/h5909.out 2>&1 &
wait
