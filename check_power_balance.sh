#!/bin/bash
echo "=== Per-run Prad / Pheat / Pec balance from digests ==="
python3 << 'PYEOF'
import re
from pathlib import Path

OUT_BASE = Path(r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\outputs")

print(f"{'Run':<55} {'Pheat':>8} {'Pec':>8} {'Pohm':>8} {'Pα':>8} {'Paux_tot':>8} {'Prad':>10} {'Psol':>10} {'Q':>6}")
print("-" * 130)

for d in sorted(OUT_BASE.glob("2026*_FPP_b4.7_i8.0_dn*")):
    p = d / "fuse_result.txt"
    if not p.exists():
        continue
    txt = p.read_text(encoding="utf-8", errors="replace")

    def find(label):
        m = re.search(rf'{re.escape(label)}\s*→\s*([\d.eE+\-NaIninfity]+)\s*\[?([^\]]*)?', txt)
        if not m: return None
        v = m.group(1).strip()
        if v.lower() in ("nan",): return None
        if v.lower() in ("inf","-inf","infinity","-infinity"):
            return float(v) if "inf" in v.lower() and v.lower() != "nan" else None
        try: return float(v)
        except: return None

    bn = d.name
    Phe  = find("Pheat")
    Pec  = find("Pec")
    Pohm = find("Pohm")
    Pa   = find("Pα")
    Paux = find("Paux_tot")
    Prad = find("Prad_tot")
    Psol = find("Psol")
    Q    = find("Qfusion")

    def f(v, fmt="{:>8.2f}"):
        if v is None: return f"{'(none)':>8}"
        return fmt.format(v)

    def f10(v):
        if v is None: return f"{'(none)':>10}"
        return f"{v:>10.2f}"

    def fQ(v):
        if v is None: return f"{'(none)':>6}"
        return f"{v:>6.2f}"

    print(f"{bn:<55} {f(Phe)} {f(Pec)} {f(Pohm)} {f(Pa)} {f(Paux)} {f10(Prad)} {f10(Psol)} {fQ(Q)}")
PYEOF
