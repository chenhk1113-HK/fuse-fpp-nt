#!/bin/bash
# Combined launch: Ar sweep (3 runs) + PT reference (1 run).
# Sequential — FUSE on this box is single-process per BLAS/OpenBLAS config.
# Wall estimate: 4 x 16 min = ~64 min.
set -e
echo "===== LAUNCHING TIER-2 AR SWEEP ====="
bash /home/lamkuenai/run_t2_ar_sweep.sh
echo
echo "===== LAUNCHING PT REFERENCE ====="
bash /home/lamkuenai/run_pt_reference.sh
echo
echo "===== ALL DONE ====="
