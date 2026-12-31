#!/bin/bash
# one lane: work through the groups given, 1,200 s each in turn, until all are settled or DONE time. sup.sh LANE ENDTIME GROUPS...
L=$1;E=$2;shift 2
while [ $(date +%s) -lt $E ];do n=0
 for g in "$@";do f=s1/${g}_2840.json
  if [ -f $f ] && python3 -c "import json,sys;s=json.load(open('$f'));sys.exit(0 if not s['open'] or s['found'] else 1)";then continue;fi
  n=1;[ $(date +%s) -lt $E ] && python3 split.py $g 2840 5 1200 s1 >> s1/log 2>&1
 done;[ $n = 0 ] && break;done;echo "lane $L ended $(date +%T)" >> s1/log
