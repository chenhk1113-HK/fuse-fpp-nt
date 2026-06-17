#!/bin/bash
# Tier-3 minimal Lengyel sweep for v6d.6a.
# Per review-6: "Lengyel: NT unseeded and NT Ne 2% (confirm q_rad sensitivity)."
# 2 cases, ~10-12 min wall each = ~25 min total.

set -e

ENGINE=/home/lamkuenai/fuse_engine_v6d6a.jl
OUT_BASE=/tmp/fuse_v6d6a_tier3
mkdir -p $OUT_BASE

# Common args
B0=4.7
IP=8.0
DELTA=-0.1    # NT (negative triangularity)
PAUX=90.0
HEAT_SPREAD=0.05
NT_H98=1.25

echo "=== Tier-3: Lengyel NT unseeded ==="
rm -f /tmp/fuse_result.json /tmp/fuse_bnd_diag*.json /tmp/fuse_profiles.json
/home/lamkuenai/julia_bin $ENGINE \
    --b0 $B0 --ip $IP --delta $DELTA --paux $PAUX \
    --ne-fraction 0.0 --ar-fraction 0.0 \
    --divertor-model lengyel --heat-spread $HEAT_SPREAD \
    --nt-h98 $NT_H98 --nt-h98-enabled true \
    --output-dir $OUT_BASE/nt_ne0_lg
cp /tmp/fuse_result.json $OUT_BASE/nt_ne0_lg.json
echo "=== Tier-3: Lengyel NT Ne 2% ==="
rm -f /tmp/fuse_result.json /tmp/fuse_bnd_diag*.json /tmp/fuse_profiles.json
/home/lamkuenai/julia_bin $ENGINE \
    --b0 $B0 --ip $IP --delta $DELTA --paux $PAUX \
    --ne-fraction 0.02 --ar-fraction 0.0 \
    --divertor-model lengyel --heat-spread $HEAT_SPREAD \
    --nt-h98 $NT_H98 --nt-h98-enabled true \
    --output-dir $OUT_BASE/nt_ne2p_lg
cp /tmp/fuse_result.json $OUT_BASE/nt_ne2p_lg.json

echo "=== Tier-3 sweep done ==="
ls -la $OUT_BASE/
