"""Build the source bundle zip for delivery to Telegram."""
import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt")
ZIP_OUT = ROOT / "FUSE_NT_FPP_Source_20260615.zip"

# What to include
INCLUDE_PATTERNS = [
    "code/server/fuse_engine.jl",
    "code/server/run_nt_sweep_T1.sh",
    "code/server/run_nt_sweep_T1_P1.sh",
    "code/server/run_nt_sweep_T2_Ne.sh",
    "code/build_report.py",
    "code/build_code_pdf.py",
    "code/engineering_gate_v3.py",
    "code/parse_check.jl",
    "code/tabulate_results.jl",
    "code/run_t2_lengyel.sh",
    "code/run_all_t2_and_pt.sh",
    "code/run_pt_reference.sh",
    "code/run_t2_ar_sweep.sh",
    "code/probe_divertor.jl",
    "sweep_sweepT1P1_20260615.csv",
    "sweep_sweepT1_20260615.csv",
    "README.md",
    "FUSE_NT_FPP_Report_20260615.pdf",
    "FUSE_NT_FPP_Engine_Code_20260615.pdf",
]

# Key result files (one key result per run)
RESULT_FILES = [
    "outputs/20260615_DIVFIX_FPP_b4.7_i8.0_dn0p10_ne2pct_sl/fuse_result.json",
    "outputs/20260615_DIVFIX_FPP_b4.7_i8.0_dn0p10_ne2pct_sl/fuse_result.txt",
    "outputs/20260615_PT_FPP_b4.7_i8.0_dp0p30_sl/fuse_result.json",
    "outputs/20260615_PT_FPP_b4.7_i8.0_dp0p30_sl/fuse_result.txt",
    "outputs/20260615_T2LENGYEL_FPP_b4.7_i8.0_dn0p10_ar0p0_lg/fuse_result.json",
    "outputs/20260615_T2AR_FPP_b4.7_i8.0_dn0p10_ar0p0_sl/fuse_result.json",
    "outputs/20260615_T2AR_FPP_b4.7_i8.0_dn0p10_ar0p005_sl/fuse_result.json",
    "outputs/20260615_T2AR_FPP_b4.7_i8.0_dn0p10_ar0p01_sl/fuse_result.json",
]

# Tier 1 run results (all 4 — these are the validated Tier 1 sweep)
TIER1_DIRS = [
    "20260615_094031_FPP_b4.7_i8.0_dn0p10_P1",
    "20260615_095554_FPP_b4.7_i8.0_dn0p20_P1",
    "20260615_101139_FPP_b4.7_i8.0_dn0p30_P1",
    "20260615_102703_FPP_b4.7_i8.0_dn0p40_P1",
]
for d in TIER1_DIRS:
    for fn in ["fuse_result.json", "fuse_result.txt"]:
        RESULT_FILES.append(f"outputs/{d}/{fn}")

all_files = INCLUDE_PATTERNS + RESULT_FILES

# Build the zip
with zipfile.ZipFile(ZIP_OUT, 'w', zipfile.ZIP_DEFLATED) as zf:
    for rel_path in all_files:
        src = ROOT / rel_path
        if not src.exists():
            print(f"  [skip] {rel_path} (not found)")
            continue
        # Use forward slashes in zip paths
        arcname = rel_path.replace('\\', '/')
        zf.write(src, arcname)
        print(f"  [add]  {rel_path}  ({src.stat().st_size:,} bytes)")

print(f"\nZip written: {ZIP_OUT} ({ZIP_OUT.stat().st_size:,} bytes)")
