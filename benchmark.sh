#!/usr/bin/env bash
OUT=results/overnight
mkdir -p $OUT/svg
SUITE=instances_suite_overnight

[ -d $SUITE ] || gen_grid suite --seeds 2 -o $SUITE

# Resumable: skips instances already in the CSV
for f in $SUITE/*.json; do
  name=$(basename "$f" .json)
  grep -q "^$name," $OUT/exact.csv 2>/dev/null && continue
  route_grid "$f" -t 1200 --svg-dir $OUT/svg --csv $OUT/exact.csv >> $OUT/run.log 2>&1
done