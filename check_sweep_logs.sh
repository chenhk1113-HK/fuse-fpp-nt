#!/bin/bash
echo "=== Per-run engine log: full event timeline ==="
for d in /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_*_FPP_b4.7_i8.0_dn*; do
  bn=$(basename $d)
  # Find the log: dn0pNN label is in dir name
  LABEL=$(echo "$bn" | grep -oE 'dn0p[0-9]+')
  LOG="/home/lamkuenai/run_sweepT1_${LABEL}.log"
  echo ""
  echo "############################################################"
  echo "### $bn  (log: $LOG)"
  echo "############################################################"
  if [ ! -f "$LOG" ]; then
    echo "  MISSING LOG"
    continue
  fi
  echo "  --- [engine] / PROGRESS events ---"
  grep -E "\[engine\]|PROGRESS" "$LOG" | sed 's/^/    /'
  echo ""
  echo "  --- FAILED events ---"
  grep -E "FAILED|AssertionError|Jt profile" "$LOG" | sed 's/^/    /' || echo "    (none)"
done
