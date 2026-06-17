#!/bin/bash
# v6 — 3-case V4 suite with v6 engine (digest skipped, gather_result() hoisted).
# Confirms model-specific fields land in the JSON for unseeded, Ne 2%, Ar 0.5%.
# Output: /tmp/fuse_result_v6_*.json + engine logs.
set -e
cd /home/lamkuenai
ENGINE=/home/lamkuenai/fuse_engine_v6.jl
OUT_BASE=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs
TS=$(date -u +%Y%m%d_%H%M%S)
WSL_OUT_BASE="${OUT_BASE}/${TS}_LENGYEL_v6_3case"
mkdir -p "$WSL_OUT_BASE"

run_case() {
    local TAG=$1
    local NE_FRAC=$2
    local AR_FRAC=$3
    local OUT_DIR="/tmp/fuse_v6_${TAG}"
    local LOG="${WSL_OUT_BASE}/${TAG}.log"
    echo "=== [v6] ${TAG} ne=${NE_FRAC} ar=${AR_FRAC} ==="
    rm -f /tmp/fuse_result.json
    /home/lamkuenai/julia_bin "$ENGINE" \
        --b0 4.7 --ip 8.0 --delta -0.1 \
        --paux 90.0 --ne-fraction "${NE_FRAC}" --ar-fraction "${AR_FRAC}" \
        --divertor-model lengyel --heat-spread 0.05 \
        --nt-h98 1.25 --nt-h98-enabled true \
        --output-dir "${OUT_DIR}" > "$LOG" 2>&1
    local EXIT=$?
    echo "[v6] ${TAG} exit=${EXIT}"
    if [ -f /tmp/fuse_result.json ]; then
        cp /tmp/fuse_result.json "${WSL_OUT_BASE}/${TAG}.json"
        local SIZE=$(stat -c%s "${WSL_OUT_BASE}/${TAG}.json")
        echo "[v6] ${TAG} saved ${TAG}.json (${SIZE} bytes)"
    else
        echo "[v6] ${TAG} MISSING /tmp/fuse_result.json — see ${LOG}"
    fi
    # Quick verdict print
    if [ -f "${WSL_OUT_BASE}/${TAG}.json" ]; then
        /home/lamkuenai/julia_bin -e '
        using JSON
        d = JSON.parsefile("'"${WSL_OUT_BASE}/${TAG}.json"'")
        println("--- '"${TAG}"' verdict ---")
        println("  divertor_status               : ", d["divertor_status"])
        println("  divertor_n_targets            : ", d["divertor_n_targets"])
        println("  q_perp_peak_MWm2              : ", d["q_perp_peak_MWm2"])
        println("  q_rad_MWm2                    : ", d["q_rad_MWm2"])
        println("  q_parallel_omp_MWm2           : ", d["q_parallel_omp_MWm2"])
        println("  q_parallel_target_MWm2        : ", d["q_parallel_target_MWm2"])
        println("  zeff_up                       : ", d["zeff_up"])
        println("  lambda_target_m               : ", d["lambda_target_m"])
        println("  f_pol_projection              : ", d["f_pol_projection"])
        println("  f_perp_projection             : ", d["f_perp_projection"])
        println("  model_specific_results count  : ", length(d["model_specific_results"]))
        println("  model_specific_capture_status : ", d["model_specific_capture_status"])
        println("  H98_achieved                  : ", d["H98_achieved"])
        println("  H98_status                    : ", d["H98_status"])
        println("  H98_target                    : ", d["H98_target"])
        println("  energy_balance_status         : ", d["energy_balance_status"])
        println("  prad_tot_source               : ", d["prad_tot_source"])
        println("  |Prad_tot|/Pheat              : ", round(abs(d["Prad_tot_MW"])/d["Pheat_MW"], digits=3))
        println("  Pheat / Paux / Pfus (MW)      : ", d["Pheat_MW"], " / ", d["Paux_EFL_MW"], " / ", d["Pfus_MW"])
        println("  Q                             : ", d["Q"])
        # SOL-side detachment check (Block A): if q_rad and q_parallel_omp are
        # both finite, report the q_rad/q_parallel_omp ratio.
        if isfinite(d["q_rad_MWm2"]) && isfinite(d["q_parallel_omp_MWm2"]) && d["q_parallel_omp_MWm2"] > 0
            println("  q_rad / q_parallel_omp        : ", round(d["q_rad_MWm2"]/d["q_parallel_omp_MWm2"], digits=3))
        else
            println("  q_rad / q_parallel_omp        : NaN (one or both not finite)")
        end
        '
    fi
    echo
}

run_case ne0   0.0  0.0
run_case ne2p  0.02 0.0
run_case ar0p5 0.0  0.005
echo "[v6] all 3 cases complete. Output dir: ${WSL_OUT_BASE}"
