# pipe.sh NAME RHO EFF SMAX : joins of plan nb/NAME.sel and the fast joining search
n=$1; b=nb/$n.sel; export GRP=-; python3 dumpd2.py $b nb/$n.D 2>&1 | tail -1
timeout 60 ./dfs2 $b nb/$n.D $2 1 25 0 1 nb/$n.cy $3 > nb/$n.log; ./mv2lib $b tpl $4 > nb/$n.m; python3 cyc2lib.py $b nb/$n.l nb/$n.cy | cut -c1-90 > nb/$n.log2; cat nb/$n.l nb/$n.m | sort -u > nb/$n.lib
timeout 60 ./units $b nb/$n.lib 1 4 .4 45 1 nb/$n.out 2 2700 .45 > nb/$n.un; echo "== $n"; head -5 nb/$n.log; cat nb/$n.log2 nb/$n.un
