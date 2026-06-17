#!/bin/bash
# v6 — PT pair (Lengyel only, since Stangeby has the documented impurity-API gap).
# δ = +0.3 (PT), unseeded + Ne 2%. This satisfies the V4 critique's
# "PT pair only if A closes and B lands" gating — A is closed (energy
# balance caveat in JSON), B is landed (model-specific fields in JSON).
# Stangeby PT run is intentionally NOT done; see stangeby_impurity_caveat.
set -e
cd /home/lamkuenai
ENGINE=/home/lamkuenai/fuse_engine_v6.jl
OUT_BASE=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs
TS=$(date -u +%Y%m%d_%H%M%S)
WSL_OUT_BASE="${OUT_BASE}/${TS}_LENGYEL_v6_PT_pair"
mkdir -p "$WSL_OUT_BASE"

run_case() {
    local TAG=$1
    local DELTA=$2
    local NE_FRAC=$3
    local AR_FRAC=$4
    local OUT_DIR="/tmp/fuse_v6_pt_${TAG}"
    local LOG="${WSL_OUT_BASE}/${TAG}.log"
    echo "=== [v6-PT] ${TAG} delta=${DELTA} ne=${NE_FRAC} ar=${AR_FRAC} ==="
    rm -f /tmp/fuse_result.json
    /home/lamkuenai/julia_bin "$ENGINE" \
        --b0 4.7 --ip 8.0 --delta "${DELTA}" \
        --paux 90.0 --ne-fraction "${NE_FRAC}" --ar-fraction "${AR_FRAC}" \
        --divertor-model lengyel --heat-spread 0.05 \
        --nt-h98 1.25 --nt-h98-enabled false \
        --output-dir "${OUT_DIR}" > "$LOG" 2>&1
    local EXIT=$?
    echo "[v6-PT] ${TAG} exit=${EXIT}"
    if [ -f /tmp/fuse_result.json ]; then
        cp /tmp/fuse_result.json "${WSL_OUT_BASE}/${TAG}.json"
        local SIZE=$(stat -c%s "${WSL_OUT_BASE}/${TAG}.json")
        echo "[v6-PT] ${TAG} saved ${TAG}.json (${SIZE} bytes)"
    else
        echo "[v6-PT] ${TAG} MISSING /tmp/fuse_result.json — see ${LOG}"
    fi
    if [ -f "${WSL_OUT_BASE}/${TAG}.json" ]; then
        /home/lamkuenai/julia_bin -e '
        using JSON
        d = JSON.parsefile("'"${WSL_OUT_BASE}/${TAG}.json"'")
        println("--- '"${TAG}"' verdict ---")
        println("  delta_resolved                : ", get(d, "delta_resolved", "MISSING"))
        println("  delta_source                  : ", get(d, "delta_source", "MISSING"))
        println("  divertor_status               : ", d["divertor_status"])
        println("  divertor_n_targets            : ", d["divertor_n_targets"])
        println("  q_perp_peak_MWm2              : ", d["q_perp_peak_MWm2"])
        println("  q_rad_MWm2                    : ", d["q_rad_MWm2"])
        println("  q_parallel_omp_MWm2           : ", d["q_parallel_omp_MWm2"])
        println("  q_parallel_target_MWm2        : ", d["q_parallel_target_MWm2"])
        println("  zeff_up                       : ", d["zeff_up"])
        println("  Pheat / Paux / Pfus (MW)      : ", d["Pheat_MW"], " / ", d["Paux_EFL_MW"], " / ", d["Pfus_MW"])
        println("  Q                             : ", d["Q"])
        if isfinite(d["q_rad_MWm2"]) && isfinite(d["q_parallel_omp_MWm2"]) && d["q_parallel_omp_MWm2"] > 0
            r = d["q_rad_MWm2"]/d["q_parallel_omp_MWm2"]
            println("  q_rad / q_parallel_omp        : ", round(r, digits=3))
        else
            println("  q_rad / q_parallel_omp        : N/A")
        end
        '
    fi
    echo
}

# PT δ=+0.3, unseeded and Ne 2%
run_case PT_ne0   0.3  0.0  0.0
run_case PT_ne2p  0.3  0.02 0.0
echo "[v6-PT] PT pair complete. Output dir: ${WSL_OUT_BASE}"
