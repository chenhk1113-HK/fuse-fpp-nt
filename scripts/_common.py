"""Shared helpers for the v6d.7-realism post-processors.

Pure stdlib. This module is imported by:
  scripts/realism_score.py      (cycle 1)
  scripts/radiation_budget.py  (cycle 2)
  scripts/diagnostic_factors.py (cycle 3)

If you change anything here, all three suites must remain GREEN:
  python tests/test_realism_score.py
  python tests/test_radiation_budget.py
  python tests/test_diagnostic_factors.py
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path
from typing import Any


# ---------- field helpers -------------------------------------------------

def _f(d: dict, *keys: str, default=None) -> Any:
    """Get the first finite numeric value from any of the listed keys.

    Strings that parse as numbers are accepted; lists/tuples are skipped;
    NaN/Inf are treated as missing. Returns `default` if none of the keys
    yields a usable number.
    """
    for k in keys:
        if k in d and d[k] is not None:
            v = d[k]
            if isinstance(v, str):
                try:
                    v = float(v)
                except (TypeError, ValueError):
                    continue
            if isinstance(v, (int, float)):
                f = float(v)
                if math.isfinite(f):
                    return f
    return default


def _is_neg_tri(delta: float | None) -> bool:
    return delta is not None and delta < 0.0


# ---------- path / file helpers ----------------------------------------------

def _read_json(path: Path) -> tuple[dict | None, str | None]:
    try:
        with open(path) as f:
            return json.load(f), None
    except json.JSONDecodeError as e:
        return None, f"JSON decode error: {e}"
    except OSError as e:
        return None, f"I/O error: {e}"


def _expand_targets(targets: list[Path]) -> list[Path]:
    """Expand any directory entries by globbing for *_result.json under them.

    Deduplicates by resolved path so files matched by both
    `fuse_result.json` and `*_result.json` patterns appear once.
    """
    out: list[Path] = []
    seen: set[Path] = set()
    for t in targets:
        if t.is_dir():
            for pat in ("*_result.json", "fuse_result.json"):
                for sub in sorted(t.rglob(pat)):
                    rp = sub.resolve()
                    if rp not in seen:
                        seen.add(rp)
                        out.append(sub)
        elif t.exists():
            rp = t.resolve()
            if rp not in seen:
                seen.add(rp)
                out.append(t)
        else:
            print(f"!! not found: {t}", file=sys.stderr)
    return out


# ---------- CSV / table helpers ----------------------------------------------

def _csv_writer(fieldnames: list[str]) -> csv.DictWriter:
    w = csv.DictWriter(sys.stdout, fieldnames=fieldnames)
    w.writeheader()
    return w


# ---------- Greenwald formula (small one-liner used in cycle-3 cross-mach) ---

def greenwald_density_1e20(Ip_MA: float, a: float) -> float | None:
    """Practical-units Greenwald density n_GW [10^20 m^-3] = Ip_MA / (π a²).

    Reference: Greenwald 1988 NF 28 2199. Practical form uses Ip in MA,
    minor radius in m, density in 10^20 m^-3. Caller multiplies by
    their n_e [10^20 m^-3] to get f_gw = n_e / n_GW.

    Returns None if a <= 0 (avoid divide-by-zero).
    """
    if a is None or a <= 0:
        return None
    return Ip_MA / (math.pi * a * a)
