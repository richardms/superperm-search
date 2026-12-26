#!/bin/bash
# Four n=7 chains from random starts, 40 minutes each (the runs of 23 December).  Build tsp first.
cd "$(dirname "$0")" && mkdir -p out
SECS=${1:-2400}
./tsp 7 101 $SECS 0.52 0.30 out/n7_A > out/n7_A.out 2>&1 &
./tsp 7 102 $SECS 0.50 0.33 out/n7_B > out/n7_B.out 2>&1 &
./tsp 7 103 $SECS 0.56 0.28 out/n7_C > out/n7_C.out 2>&1 &
./tsp 7 104 $SECS 0.48 0.34 out/n7_D > out/n7_D.out 2>&1 &
wait
