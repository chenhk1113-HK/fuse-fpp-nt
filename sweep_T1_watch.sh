#!/bin/bash
# Watchdog — polls every 60s, prints compact heartbeat
# Run: bash /home/lamkuenai/sweep_T1_watch.sh &
# Outputs to /home/lamkuenai/sweep_T1_watch.log
LOG="/home/lamkuenai/sweep_T1_watch.log"
SWEEP_LOG_DIR="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"

echo "[watch] starting at $(date '+%Y-%m-%dT%H:%M:%S')" > "$LOG"
for i in $(seq 1 90); do
  sleep 60
  TS=$(date '+%H:%M:%S')
  echo "" >> "$LOG"
  echo "=== T+${i}min [$TS] ===" >> "$LOG"

  # Sweep process
  SWEEP_PID=$(ps aux 2>&1 | grep "run_nt_sweep_T1" | grep -v grep | awk '{print $2}' | head -1)
  JULIA_PID=$(ps aux 2>&1 | grep "fuse_engine.jl" | grep -v grep | awk '{print $2}' | head -1)
  echo "  sweep_pid=${SWEEP_PID:-none} julia_pid=${JULIA_PID:-none}" >> "$LOG"

  # Current run log
  LATEST_RUN_LOG=$(ls -t $SWEEP_LOG_DIR/run_sweepT1_*.log 2>/dev/null | head -1)
  if [ -n "$LATEST_RUN_LOG" ]; then
    HB_LINE=$(grep -E "PROGRESS|\[engine\] (init|actor|total|complete|DONE)|FAILED" "$LATEST_RUN_LOG" 2>/dev/null | tail -3)
    if [ -n "$HB_LINE" ]; then
      echo "  --- last 3 engine events from $(basename $LATEST_RUN_LOG) ---" >> "$LOG"
      echo "$HB_LINE" | sed 's/^/  /' >> "$LOG"
    fi
  fi

  # Latest output dir
  LATEST_OUT=$(ls -1td $OUT_BASE/2026*_FPP_b4.7_i8.0_d* 2>/dev/null | head -1)
  if [ -n "$LATEST_OUT" ]; then
    HB_FILE="$LATEST_OUT/fuse_engine.heartbeat"
    if [ -f "$HB_FILE" ]; then
      echo "  --- heartbeat ---" >> "$LOG"
      cat "$HB_FILE" | sed 's/^/  /' >> "$LOG"
    fi
  fi

  # Exit if sweep done
  if [ -z "$SWEEP_PID" ] && [ -z "$JULIA_PID" ]; then
    echo "[watch] sweep process gone at T+${i}min — exiting" >> "$LOG"
    break
  fi
done
echo "[watch] finished at $(date '+%Y-%m-%dT%H:%M:%S')" >> "$LOG"
