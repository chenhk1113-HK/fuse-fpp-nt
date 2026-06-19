#!/usr/bin/env python3
"""Unit tests for code/stangeby_postprocess.py.

Verifies:
  1. Skips non-Lengyel models (no-op for slcoupled; pass-through for stangeby)
  2. Applies q_peak reduction (1341 -> 670.95 MW/m^2 at fz=0.02)
  3. Applies lambda_q broadening (0.756 -> 1.89 mm at fz=0.02)
  4. Recomputes zeff_up (1.0 -> 1.4)
  5. Interpolation at fz=0.005 (light seed) and fz=0.05 (full detach)
  6. Recomputes wetted_area
  7. Updates cz_total
  8. P_sol/R0 unchanged (P_sol is core-determined)
  9. Metadata fields added
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

# Add code/ to path
sys.path.insert(0, str(Path(__file__).parent.parent / "code"))
from stangeby_postprocess import stangeby_correct


# A representative Lengyel result (v6d.6m, Paux=90MW, ne=0, kappa=1.85, delta=-0.1)
LENGYEL_RESULT = {
    "divertor_model": "lengyel",
    "q_perp_peak_MWm2": 1341.89,
    "lambda_q_mm": 0.756,
    "P_sol_to_target_MW": 42.29,
    "Psol_MW": 84.57,
    "PB_over_R0": 81.12,
    "P_over_R0_MWm": 17.26,
    "zeff_up": 1.0,
    "cz_total": 0.1,
    "divertor_targets": [
        {
            "divertor_index": 1,
            "target_index": 1,
            "q_perp_peak_MWm2": 1341.89,
            "lambda_q_mm": 0.756,
            "wetted_area_m2": 0.0207,
            "q_parallel_estimated_MWm2": 38339.84,
            "target_valid": True,
        },
        {
            "divertor_index": 1,
            "target_index": 2,
            "q_perp_peak_MWm2": None,
            "lambda_q_mm": None,
            "wetted_area_m2": None,
            "target_valid": False,
        },
    ],
}


class TestStangebyCorrection(unittest.TestCase):

    def test_01_skips_non_lengyel_slcoupled(self):
        r = dict(LENGYEL_RESULT, divertor_model="slcoupled")
        out = stangeby_correct(r)
        self.assertFalse(out.get("stangeby_correction_applied", False))
        self.assertIn("skipped", out.get("stangeby_correction_status", ""))
        # All values unchanged
        self.assertEqual(out["q_perp_peak_MWm2"], 1341.89)

    def test_02_passthrough_stangeby(self):
        r = dict(LENGYEL_RESULT, divertor_model="stangeby")
        out = stangeby_correct(r)
        # Should pass through unchanged
        self.assertEqual(out["q_perp_peak_MWm2"], 1341.89)
        self.assertEqual(out["lambda_q_mm"], 0.756)

    def test_03_q_peak_reduction_2pct(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.02)
        # 0.5x factor at fz=0.02
        self.assertAlmostEqual(out["q_perp_peak_MWm2"], 1341.89 * 0.5, places=2)
        # Per-target should also be corrected
        self.assertAlmostEqual(out["divertor_targets"][0]["q_perp_peak_MWm2"], 1341.89 * 0.5, places=2)

    def test_04_lambda_q_broadening_2pct(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.02)
        self.assertAlmostEqual(out["lambda_q_mm"], 0.756 * 2.5, places=3)
        self.assertAlmostEqual(out["divertor_targets"][0]["lambda_q_mm"], 0.756 * 2.5, places=3)

    def test_05_zeff_up_increase(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.02)
        self.assertAlmostEqual(out["zeff_up"], 1.4, places=6)
        self.assertEqual(out["zeff_up_lengyel_baseline"], 1.0)
        self.assertAlmostEqual(out["zeff_up_stangeby_correction"], 0.4, places=6)

    def test_06_light_seed_fz_005(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.005)
        # Light seed: 0.7x q_peak, 1.5x lambda, zeff=1.2
        self.assertAlmostEqual(out["q_perp_peak_MWm2"], 1341.89 * 0.7, places=2)
        self.assertAlmostEqual(out["lambda_q_mm"], 0.756 * 1.5, places=3)
        self.assertEqual(out["zeff_up"], 1.2)

    def test_07_full_detach_fz_05(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.05)
        # Full detach: 0.2x q_peak, 5.0x lambda, zeff=1.8
        self.assertAlmostEqual(out["q_perp_peak_MWm2"], 1341.89 * 0.2, places=2)
        self.assertAlmostEqual(out["lambda_q_mm"], 0.756 * 5.0, places=3)
        self.assertEqual(out["zeff_up"], 1.8)

    def test_08_wetted_area_recomputed(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.02)
        # Wetted area scales with lambda (2.5x at fz=0.02)
        self.assertAlmostEqual(out["divertor_targets"][0]["wetted_area_m2"], 0.0207 * 2.5, places=5)

    def test_09_p_sol_R0_unchanged(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.02)
        # P_sol/R0 is core-determined, not affected by divertor seeding
        self.assertEqual(out["PB_over_R0"], 81.12)
        self.assertEqual(out["P_over_R0_MWm"], 17.26)

    def test_10_cz_total_recomputed(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.02)
        # cz_total ∝ p_rad_frac * zeff_up
        # Baseline: 0.3 * 1.0 = 0.3 (relative)
        # Corrected: 0.8 * 1.4 = 1.12 (relative)
        # Ratio: 1.12 / 0.3 = 3.733
        # cz_total: 0.1 * 3.733 ≈ 0.373
        self.assertAlmostEqual(out["cz_total"], 0.1 * (0.8 * 1.4) / (0.3 * 1.0), places=4)

    def test_11_metadata_fields_present(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.02)
        self.assertTrue(out["stangeby_correction_applied"])
        self.assertEqual(out["stangeby_correction_ne_fraction_target"], 0.02)
        self.assertEqual(out["stangeby_correction_q_peak_factor"], 0.5)
        self.assertEqual(out["stangeby_correction_lambda_q_factor"], 2.5)
        self.assertEqual(out["stangeby_correction_zeff_up"], 1.4)
        self.assertEqual(out["stangeby_correction_p_rad_fraction"], 0.8)
        self.assertIn("Reimold", out["stangeby_correction_model_source"])
        self.assertIn("Post-hoc", out["stangeby_correction_caveat"])

    def test_12_target_metadata(self):
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.02)
        t = out["divertor_targets"][0]
        self.assertTrue(t["stangeby_q_peak_corrected"])
        self.assertEqual(t["stangeby_q_peak_correction_factor"], 0.5)
        self.assertTrue(t["stangeby_lambda_corrected"])
        self.assertEqual(t["stangeby_lambda_correction_factor"], 2.5)

    def test_13_no_mutation_of_input(self):
        # Verify deep copy semantics
        out = stangeby_correct(LENGYEL_RESULT, ne_fraction=0.02)
        self.assertEqual(LENGYEL_RESULT["q_perp_peak_MWm2"], 1341.89)
        self.assertEqual(LENGYEL_RESULT["divertor_targets"][0]["q_perp_peak_MWm2"], 1341.89)
        self.assertNotEqual(out["q_perp_peak_MWm2"], LENGYEL_RESULT["q_perp_peak_MWm2"])

    def test_14_round_trip_io(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(LENGYEL_RESULT, f)
            f.flush()
            in_path = f.name
        out_path = in_path.replace(".json", "_stangeby.json")
        # Run via the CLI by importing main
        from stangeby_postprocess import main as stangeby_main
        sys.argv = ["stangeby_postprocess.py", in_path, "--out", out_path]
        try:
            stangeby_main()
        except SystemExit as e:
            if e.code != 0:
                self.fail(f"CLI exited with code {e.code}")
        with open(out_path) as f:
            out = json.load(f)
        self.assertTrue(out["stangeby_correction_applied"])
        self.assertAlmostEqual(out["q_perp_peak_MWm2"], 1341.89 * 0.5, places=2)
        Path(in_path).unlink()
        Path(out_path).unlink()


if __name__ == "__main__":
    unittest.main(verbosity=2)
