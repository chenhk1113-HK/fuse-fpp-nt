#!/usr/bin/env python3
"""Run Stangeby post-processor on all Paux scan results.

Usage: python scripts/apply_stangeby_to_scan.py outputs/paux_scan/

Reads each outputs/paux_scan/paux_NNMW/ne0_v6d6o_clirefactor_result.json,
applies the Stangeby correction at fz(Ne)=0.02, writes a
ne0_v6d6o_clirefactor_result_stangeby.json next to each original.
Then produces a comparison table: Lengyel baseline vs Stangeby seeded.
"""
import json
import sys
from pathlib import Path

# Add code/ to path
sys.path.insert(0, str(Path(__file__).parent.parent / "code"))
from stangeby_postprocess import stangeby_correct


def main():
    if len(sys.argv) < 2:
        print("Usage: python apply_stangeby_to_scan.py <paux_scan_dir>")
        sys.exit(2)
    scan_dir = Path(sys.argv[1])
    if not scan_dir.is_dir():
        print(f"ERROR: {scan_dir} is not a directory", file=sys.stderr)
        sys.exit(1)

    files = sorted(scan_dir.glob("*/ne0_v6d6o_clirefactor_result.json"))
    print(f"Found {len(files)} result files in {scan_dir}")
    if not files:
        print("ERROR: no result files found", file=sys.stderr)
        sys.exit(1)

    print()
    print(f"{'Paux (MW)':>10}  {'q_perp (MW/m^2)':>22}  {'lambda_q (mm)':>18}  {'zeff':>6}  {'q_perp_red':>10}  {'lambda_broad':>12}")
    print("-" * 90)

    comparison_rows = []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            leng = json.load(fh)
        if leng.get("divertor_model") != "lengyel":
            print(f"  skip {f.parent.name}: model={leng.get('divertor_model')}")
            continue
        stang = stangeby_correct(leng, ne_fraction=0.02)
        out_path = f.with_name(f.stem + "_stangeby.json")
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(stang, fh, indent=2, ensure_ascii=False)
        paux = int(f.parent.name.replace("paux_", "").replace("MW", ""))
        qp_l = leng.get("q_perp_peak_MWm2")
        qp_s = stang.get("q_perp_peak_MWm2")
        lam_l = leng.get("lambda_q_mm")
        lam_s = stang.get("lambda_q_mm")
        zeff_s = stang.get("zeff_up")
        print(f"{paux:>10d}  {qp_l:>10.1f} -> {qp_s:>8.1f}  {lam_l:>8.3f} -> {lam_s:>6.3f}  {zeff_s:>6.2f}  "
              f"{stang['stangeby_correction_q_peak_factor']:>9.2f}x  {stang['stangeby_correction_lambda_q_factor']:>11.2f}x")
        comparison_rows.append({
            "paux_MW": paux,
            "q_perp_lengyel_MWm2": qp_l,
            "q_perp_stangeby_MWm2": qp_s,
            "lambda_q_lengyel_mm": lam_l,
            "lambda_q_stangeby_mm": lam_s,
            "zeff_stangeby": zeff_s,
        })

    # Write combined table
    out_table = scan_dir / "stangeby_comparison_table.json"
    with open(out_table, "w", encoding="utf-8") as fh:
        json.dump(comparison_rows, fh, indent=2)
    print()
    print(f"Wrote comparison table: {out_table}")


if __name__ == "__main__":
    main()
