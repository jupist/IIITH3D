#!/bin/bash
# all floors in parallel
cd "$(dirname "$0")"
for a in "nilgiri 0" "nilgiri 1" "nilgiri 2" "vindhya 1" "vindhya 2" "vindhya 3" "himalaya 1" "himalaya 2" "himalaya 3" "himalaya 4" "himalaya 5" "himalaya 6"; do timeout 100 .venv/bin/python build_floors.py $a 2>&1 | tail -4 & done; wait
