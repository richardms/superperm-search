#!/bin/bash
# one open group: more blocks by price, then split search. grp.sh GROUP ML DELTA SEC
g=$1; h=$(echo $g | sed 's/g0*\([0-9]*\)_.*/\1/'); cap=$(python3 -c "print(21060/$h)")
[ -s cg/$g.fin ] && exit
[ -s cg/$g.L.cols ] || timeout 400 python3 cg.py g9/$g co9/$g $cap $2 60000000 6 $3 0 1 cg/$g.L > cg/$g.lL 2>&1
timeout $(($4+60)) python3 split11.py cg/$g.L.cols $cap 4 $4 cg/$g.st.json > cg/$g.fin 2>&1; echo "$g $(tail -1 cg/$g.lL | cut -c1-90) | $(tail -2 cg/$g.fin | tr '\n' ' ')" >> grp.log
