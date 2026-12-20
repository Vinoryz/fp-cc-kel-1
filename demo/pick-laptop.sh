#!/usr/bin/env bash
# demo/pick-laptop.sh - choose the laptop to pull, at random, on camera.
#   demo/pick-laptop.sh            # one of hosts 2-6
#   demo/pick-laptop.sh 3 5 6      # only from these (e.g. laptops whose owners are present)
set -euo pipefail
hosts=("$@"); [ ${#hosts[@]} -gt 0 ] || hosts=(2 3 4 5 6)
declare -A owner=([2]=Romeo [3]=Ronaldo [4]=Sasuke [5]=James [6]=Kobe)
n="$(printf '%s\n' "${hosts[@]}" | shuf -n1)"
echo "$(date '+%F %T')  laptop to pull: host $n (${owner[$n]:-?})"
