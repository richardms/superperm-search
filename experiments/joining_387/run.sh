#!/usr/bin/env bash
# bash experiments/joining_387/run.sh [--full]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
for tool in positive contact_bound rejoin relocate split small_checks; do
    "${CXX:-g++}" -std=c++17 -O3 "$here/$tool.cpp" -o "$work/$tool"
done
python3 "$here/controls.py" "$work/contacts.txt"
"$work/positive" "$here/controls/generated-plan.txt"
"$work/contact_bound" "$work/contacts.txt"
python3 - "$work" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
t=str.maketrans("0123456","2601453")
(p/"relabel.txt").write_text("".join(k.translate(t)+" "+v+"\n" for k,v in
    (line.split() for line in (p/"contacts.txt").read_text().splitlines())))
PY
"$work/contact_bound" "$work/relabel.txt"
"$work/small_checks" "$here/controls/W-0021.txt"
if [[ "${1:-}" == --full ]]; then
    for word in "$here"/controls/W-*.txt; do
        echo "$(basename "$word")"
        for k in 6 8 10 12; do
            "$work/rejoin" "$word" "$k" "$work/$(basename "$word").$k"
        done
        "$work/relocate" "$word" "$work/$(basename "$word").relocate"
        "$work/split" "$word" "$work/$(basename "$word").split"
    done
else
    "$work/rejoin" "$here/controls/W-0506.txt" 6 "$work/local"
    "$work/relocate" "$here/controls/W-0506.txt" "$work/relocate"
    "$work/split" "$here/controls/W-0506.txt" "$work/split"
fi
# Preserve genuinely improved candidates before deleting the scratch directory.
if compgen -G "$work/*.fixed.txt" >/dev/null || compgen -G "$work/*.flex.txt" >/dev/null ||
   compgen -G "$work/*.merge.txt" >/dev/null || compgen -G "$work/*.split.txt" >/dev/null; then
    echo "Candidate(s) saved in $work; investigate before counting any result"
    trap - EXIT
fi
