#!/bin/bash
# Runs the parts of one list that are not finished yet, PROCS at a time.
#
#   experiments/long_paths/run_parts.sh LONGPATHS TABLE MMAX VMIN NPARTS SPLIT OUTDIR PROCS
#
# LONGPATHS is the compiled longpaths.cpp, TABLE comes from tables.py.  A part is finished when OUTDIR/pN.txt.json
# exists and OUTDIR/pN.txt has the number of lines it gives, so the script can be stopped and started again.  The reach table is built once (OUTDIR/reach.bin); the
# parts share the bounds of the window test through OUTDIR/reach.bin.window.
set -u
X=$1; T=$2; M=$3; V=$4; N=$5; SP=$6; O=$7; P=$8
mkdir -p "$O"
[ -f "$O/reach.bin" ] || REACH="$O/reach.bin" WINDOW="$O/none.window" "$X" "$T" "$T.inv" "$M" "$V" - 0 1000000000 "$SP" > "$O/reach.log" 2>&1
rm -f "$O/none.window"
seq 0 $((N-1)) | xargs -P "$P" -I{} bash -c "{ [ -f '$O/p{}.txt.json' ] && [ -f '$O/p{}.txt' ] && [ \"\$(wc -l < '$O/p{}.txt')\" -eq \"\$(sed 's/.*\\\"passed\\\": \\([0-9]*\\).*/\\1/' '$O/p{}.txt.json')\" ]; } || { REACH='$O/reach.bin' '$X' '$T' '$T.inv' $M $V '$O/p{}.tmp' {} $N $SP > '$O/p{}.log' 2>&1 && mv '$O/p{}.tmp' '$O/p{}.txt' && mv '$O/p{}.tmp.json' '$O/p{}.txt.json'; }"
