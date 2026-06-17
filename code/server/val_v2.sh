#!/bin/bash
# FUSE validation suite v2 — 5 cases with stop-rule for Ne segfault.
# Per user instruction (2026-06-15):
#  - If Ne crashes twice (once in clean process, then once more), mark Ne
#    slcoupled as blocked and switch to Ar.
#  - If both Ne AND Ar crash, finish only the no-impurity NT/PT cases and
#    report seeded divertor as blocked.
cd /home/lamkuenai

RUN_BASE="20260615_VAL_v2_FPP_b4.7_i8.0"
WSL_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"

# Run a single case. Args:
#   $1 = case tag
#   $2 = delta
#   $3 = ne fraction
#   $4 = ar fraction
#   $5 = divertor model
#   $6 = nt_h98 value (or "none")
#   $7 = nt_h98_enabled ("0" or "1")
#   $8 = note
run_case() {
    local tag="$1"
    local delta="$2"
    local ne="$3"
    local ar="$4"
    local model="$5"
    local nt_h98="$6"
    local nt_h98_en="$7"
    local note="$8"
    local TS=$(date -u +%Y%m%d_%H%M%S)
    local RUN_NAME="${TS}_${RUN_BASE}_${tag}"
    local WSL_OUT="${WSL_BASE}/${RUN_NAME}"
    mkdir -p "$WSL_OUT"
    echo ""
    echo "================================================================"
    echo "[val_v2] CASE: $tag"
    echo "  delta=$delta  ne=$ne  ar=$ar  model=$model  h98=$nt_h98  h98en=$nt_h98_en"
    echo "  note: $note"
    echo "  run_name=$RUN_NAME"
    echo "================================================================"

    local CLI="/home/lamkuenai/julia_bin /home/lamkuenai/fuse_engine.jl"
    CLI="$CLI --b0 4.7 --ip 8.0 --delta $delta"
    CLI="$CLI --paux 90.0 --ne-fraction $ne --ar-fraction $ar"
    CLI="$CLI --divertor-model $model --heat-spread 0.05"
    if [ "$nt_h98_en" = "1" ]; then
        CLI="$CLI --nt-h98 $nt_h98 --nt-h98-enabled true"
    fi
    CLI="$CLI --output-dir /tmp/fuse_${tag}_out"

    echo "[val_v2] starting: $CLI"
    local T0=$(date +%s)
    $CLI > "$WSL_OUT/engine.log" 2>&1
    local EXIT=$?
    local T1=$(date +%s)
    local ELAPSED=$((T1 - T0))
    echo "[val_v2] case $tag: exit=$EXIT, elapsed=${ELAPSED}s"

    # Check for segfault
    local SEGFAULT=0
    if [ $EXIT -eq 139 ] || [ $EXIT -eq -11 ]; then
        SEGFAULT=1
    fi
    if grep -q "signal 11\|SIGSEGV\|segfault" "$WSL_OUT/engine.log" 2>/dev/null; then
        SEGFAULT=1
    fi

    if [ $SEGFAULT -eq 1 ]; then
        echo "[val_v2]   SEGFAULT detected"
    fi

    # Copy /tmp fail-safe JSON if it exists
    if [ -f /tmp/fuse_result.json ]; then
        cp /tmp/fuse_result.json "$WSL_OUT/fuse_result.json"
        local SIZE=$(stat -c%s "$WSL_OUT/fuse_result.json")
        echo "[val_v2]   saved fuse_result.json ($SIZE bytes)"
    fi
    if [ -f /tmp/fuse_profiles.json ]; then
        cp /tmp/fuse_profiles.json "$WSL_OUT/fuse_profiles.json"
    fi
    cp "$WSL_OUT/engine.log" "/home/lamkuenai/val_v2_${tag}.engine.log"

    echo "[val_v2]   exit=$EXIT elapsed=${ELAPSED}s segfault=$SEGFAULT" >> "$SUMMARY_LOG"
    echo "[val_v2] case $tag done" >> "$SUMMARY_LOG"

    # Return: 0 = success, 1 = failure, 2 = segfault
    if [ $SEGFAULT -eq 1 ]; then
        return 2
    elif [ $EXIT -ne 0 ]; then
        return 1
    fi
    return 0
}

# Output TS
TS=$(date -u +%Y%m%d_%H%M%S)
SUMMARY_LOG=/home/lamkuenai/val_v2_summary_${TS}.log
echo "[val_v2] start time $TS" > "$SUMMARY_LOG"
echo "[val_v2] log file: $SUMMARY_LOG"
echo "[val_v2] running 5 cases sequentially with stop-rule"

# Already done: NT-baseline (smoke test at 20260615_1645)
echo "[val_v2] skipping case 1 (NT unseeded) — already done in smoke test 20260615_1645"

# Case 2: NT Ne 2% (first attempt in clean process per stop rule)
echo ""
echo "[val_v2] === CASE 2: NT Ne 2% (first/clean attempt) ==="
run_case "dn0p10_ne2pct_nt" "-0.1" "0.02" "0.0" "slcoupled" "1.25" "1" "NT_Ne_2pct_first_clean_attempt"
EXIT_NE1=$?
echo "[val_v2] NT Ne 2% attempt 1 exit code: $EXIT_NE1"

NE_CRASH=0
if [ $EXIT_NE1 -eq 2 ]; then NE_CRASH=1; fi

if [ $NE_CRASH -eq 1 ]; then
    echo "[val_v2] === CASE 2 RETRY: NT Ne 2% (second attempt) ==="
    run_case "dn0p10_ne2pct_nt_RETRY" "-0.1" "0.02" "0.0" "slcoupled" "1.25" "1" "NT_Ne_2pct_second_attempt"
    EXIT_NE2=$?
    echo "[val_v2] NT Ne 2% attempt 2 exit code: $EXIT_NE2"
    if [ $EXIT_NE2 -eq 2 ]; then NE_CRASH=2; fi
fi

echo "[val_v2] NE_CRASH=$NE_CRASH (0=ok, 1=crashed once, 2=crashed twice)"

# Case 3: NT Ar 0.5%
echo ""
echo "[val_v2] === CASE 3: NT Ar 0.5% ==="
run_case "dn0p10_ar0p5pct_nt" "-0.1" "0.0" "0.005" "slcoupled" "1.25" "1" "NT_Ar_0p5pct"
EXIT_AR1=$?
echo "[val_v2] NT Ar 0.5% exit code: $EXIT_AR1"

AR_CRASH=0
if [ $EXIT_AR1 -eq 2 ]; then AR_CRASH=1; fi

if [ $AR_CRASH -eq 1 ]; then
    echo "[val_v2] === CASE 3 RETRY: NT Ar 0.5% (second attempt) ==="
    run_case "dn0p10_ar0p5pct_nt_RETRY" "-0.1" "0.0" "0.005" "slcoupled" "1.25" "1" "NT_Ar_0p5pct_second_attempt"
    EXIT_AR2=$?
    echo "[val_v2] NT Ar 0.5% attempt 2 exit code: $EXIT_AR2"
    if [ $EXIT_AR2 -eq 2 ]; then AR_CRASH=2; fi
fi

echo "[val_v2] AR_CRASH=$AR_CRASH"

# Case 4: PT unseeded (no impurity)
echo ""
echo "[val_v2] === CASE 4: PT unseeded ==="
run_case "dp0p30_ne0_ar0_pt" "+0.3" "0.0" "0.0" "slcoupled" "1.25" "0" "PT_unseeded_no_impurity"
EXIT_PT_UN=$?

# Case 5: PT with same seeding as NT (or as available)
# Per user: if Ne crashed twice, switch to Ar. If Ar also crashed, finish PT-no-impurity only.
echo ""
PT_SEEDING_TAG="dp0p30_ne2pct_pt"
PT_SEEDING_ARGS="+0.3 0.02 0.0 slcoupled 1.25 0 PT_Ne_2pct"
if [ $NE_CRASH -ge 2 ] && [ $AR_CRASH -lt 1 ]; then
    echo "[val_v2] Ne crashed twice but Ar is OK — switching PT to Ar"
    PT_SEEDING_TAG="dp0p30_ar0p5pct_pt"
    PT_SEEDING_ARGS="+0.3 0.0 0.005 slcoupled 1.25 0 PT_Ar_0p5pct_(replaced_after_Ne_segfault)"
fi
if [ $NE_CRASH -ge 2 ] && [ $AR_CRASH -ge 1 ]; then
    echo "[val_v2] BOTH Ne and Ar crashed — marking seeded divertor as BLOCKED. Skipping case 5."
    SEEDED_BLOCKED=1
else
    echo "[val_v2] === CASE 5: $PT_SEEDING_TAG ==="
    run_case "$PT_SEEDING_TAG" $PT_SEEDING_ARGS
    EXIT_PT_SEED=$?
fi

echo ""
echo "================================================================"
echo "[val_v2] SUITE COMPLETE"
echo "  NE_CRASH = $NE_CRASH (0=ok, 1=crashed once, 2=crashed twice+)"
echo "  AR_CRASH = $AR_CRASH (0=ok, 1=crashed once, 2=crashed twice+)"
echo "  PT_UN exit = $EXIT_PT_UN"
if [ "${SEEDED_BLOCKED:-0}" = "1" ]; then
    echo "  SEEDED_BLOCKED = 1 (both Ne and Ar crashed)"
fi
echo "  summary log: $SUMMARY_LOG"
echo "================================================================"

# Status JSON
cat > /home/lamkuenai/val_v2_status_${TS}.json <<EOF
{
    "ts": "$TS",
    "ne_crash": $NE_CRASH,
    "ar_crash": $AR_CRASH,
    "pt_un_exit": $EXIT_PT_UN,
    "seeded_blocked": ${SEEDED_BLOCKED:-0},
    "summary_log": "$SUMMARY_LOG"
}
EOF
cat /home/lamkuenai/val_v2_status_${TS}.json
echo "[val_v2] DONE — see $SUMMARY_LOG for full run log"
