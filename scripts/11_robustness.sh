#!/bin/bash
# Robustness checks for the 824-seat gerrymanders (run after the main phase 3).
#   A) same optimiser, but votes known only per parliamentary constituency
#      (2024 PC-level results spread over each PC by population) - "2024pc"
#   B) same optimiser and AC-level votes, but a tighter +/-5% population band
# One worker, niced, rounds interleaved (r1 A, r1 B, r2 A, ...), so partial
# results stay balanced if the run has to stop. Run under tools/thermal_guard.py.
set -u
cd "$(dirname "$0")/.."
PY="$(pwd)/.venv/bin/python"
B=${BURSTS:-60}
for r in 1 2 3; do
  echo "=== $(date '+%F %T') round $r: PC-level votes"
  SCEN=s824 ROUNDS=$r WORKERS=${WORKERS:-1} nice -n 10 "$PY" -W ignore "$(pwd)/scripts/07_gerrymander.py" "$B" 2024pc
  echo "=== $(date '+%F %T') round $r: +/-5% population band"
  SCEN=s824 ROUNDS=$r TOL=0.05 WORKERS=${WORKERS:-1} nice -n 10 "$PY" -W ignore "$(pwd)/scripts/07_gerrymander.py" "$B" 2024
done
echo "=== $(date '+%F %T') combine"
SCEN=s824 "$PY" "$(pwd)/scripts/07b_combine.py" 2024pc
SCEN=s824 TOL=0.05 "$PY" "$(pwd)/scripts/07b_combine.py" 2024
echo "=== $(date '+%F %T') done"
