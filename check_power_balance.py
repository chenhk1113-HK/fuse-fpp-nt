#!/usr/bin/env python3
"""Per-run power balance check."""
import re
from pathlib import Path

OUT_BASE = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\outputs")

print(f"{'Run':<55} {'Pheat':>8} {'Pec':>8} {'Pohm':>8} {'Pa':>8} {'Paux':>8} {'Prad':>10} {'Psol':>10} {'Q':>6}")
print("-" * 130)

def find(label, txt):
    m = re.search(rf'{re.escape(label)}\s*→\s*([\d.eE+\-NaIninfity]+)\s*\[?([^\]]*)?', txt)
    if not m: return None
    v = m.group(1).strip()
    if v.lower() in ("nan",): return None
    if v.lower() in ("inf","-inf","infinity","-infinity"):
        return None
    try: return float(v)
    except: return None

for d in sorted(OUT_BASE.glob("2026*_FPP_b4.7_i8.0_dn*")):
    p = d / "fuse_result.txt"
    if not p.exists():
        continue
    txt = p.read_text(encoding="utf-8", errors="replace")

    bn   = d.name
    Phe  = find("Pheat", txt)
    Pec  = find("Pec", txt)
    Pohm = find("Pohm", txt)
    Pa   = find("Pα", txt)
    Paux = find("Paux_tot", txt)
    Prad = find("Prad_tot", txt)
    Psol = find("Psol", txt)
    Q    = find("Qfusion", txt)

    def f(v):
        if v is None: return "(none)"
        return f"{v:.2f}"

    print(f"{bn:<55} {f(Phe):>8} {f(Pec):>8} {f(Pohm):>8} {f(Pa):>8} {f(Paux):>8} {f(Prad):>10} {f(Psol):>10} {f(Q):>6}")
