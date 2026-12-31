#!/bin/bash
# one group: blocks, then exact cover below the known plan's score (21,015 letters). one.sh GROUP MAXLEN RATIO SEC
g=$1; h=$(echo $g | sed 's/g0*\([0-9]*\)_.*/\1/'); [ -s lg9/$g.$2 ] && exit
a=$(timeout 150 ./cyc g9/$g $2 $3 1 co9/$g 987654321 | sed 's/ |.*//'); [ -z "$a" ] && a="blocks timed out"
b=$(timeout $(($4+100)) python3 cov11.py co9/$g $(python3 -c "print(21060/$h)") $4 1 1 pl9/$g 2>&1 | tail -2 | tr '\n' ' ')
echo "$g h $h cap $((21060/h)) | $a | $b" > lg9/$g.$2; cat lg9/$g.$2
