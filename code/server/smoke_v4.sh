#!/bin/bash
set -e
RUN_NAME="20260615_1645_SMOKE_FPP_b4.7_i8.0_dn0p10_ne0_ar0"
WSL_OUT="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/${RUN_NAME}"
mkdir -p "$WSL_OUT"
cd "$WSL_OUT"
echo "[smoke] starting engine: $RUN_NAME"
/home/lamkuenai/julia_bin /home/lamkuenai/fuse_engine.jl \
    --b0 4.7 --ip 8.0 --delta -0.1 \
    --nt-h98 1.25 --nt-h98-enabled true \
    --paux 90.0 --ne-fraction 0.0 --ar-fraction 0.0 \
    --divertor-model slcoupled --heat-spread 0.05 \
    --output-dir /tmp/fuse_smoke_out 2>&1 | tail -50
echo "[smoke] done"
ls -la /tmp/fuse_result.json 2>&1
echo "--- result.json keys ---"
if [ -f "$WSL_OUT/fuse_result.json" ]; then
    /home/lamkuenai/julia_bin -e '
    using JSON
    d = JSON.parsefile("'"$WSL_OUT"'/fuse_result.json")
    println("=== NEW FIELDS (per user review 2026-06-15) ===")
    for k in ["H98_target","H98_achieved","Paux_launched_MW","Paux_absorbed_MW",
              "Q_absorbed","Q_launched","Palpha_MW","Pheat_MW","Prad_tot_MW",
              "Psol_EFL_MW","Psol_manual_signed_MW","Psol_manual_abs_MW",
              "Psol_manual_old_MW","energy_balance_status",
              "divertor_status","divertor_error_short","divertor_fields_valid",
              "divertor_n_targets","divertor_targets"]
        v = get(d, k, "MISSING")
        if v isa AbstractVector
            println("  $k = [array, len=$(length(v))]")
        elseif v isa AbstractDict
            println("  $k = [dict, n_keys=$(length(v))]")
        else
            println("  $k = $v")
        end
    end
    println("=== FIRST DIVERTOR TARGET ===")
    if haskey(d, "divertor_targets") && !isempty(d["divertor_targets"])
        t = d["divertor_targets"][1]
        for (k,v) in t
            println("  $k = $v")
        end
    end
    '
fi
