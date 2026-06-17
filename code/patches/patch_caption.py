import sys
path = "/home/lamkuenai/fuse_sandbox.jl"
with open(path) as f:
    src = f.read()

# Patch 3: add INVERTED-D badge to caption. Read resolved δ from dd.equilibrium if available,
# otherwise fall back to NaN (so we don't crash on failed runs).
old3 = """    local qtext = if isnan(Pfus) || isnan(Paux) || Paux < 1.0
        "**Q = ?**  Could not compute fusion gain from this run."
    else
        Q = Pfus / Paux
        if Q < 0.5
            "**Q ≈ $(round(Q, digits=2))**: the plasma produces less than half as much fusion power as you pump in. *Science experiment*, not a power plant."
        elseif Q < 1.5
            "**Q ≈ $(round(Q, digits=2))**: *scientific break-even*. Plasma makes about as much fusion power as heating. Impressive but not a power plant."
        elseif Q < 5
            "**Q ≈ $(round(Q, digits=2))**: *gain*. Plasma makes $(round(Q, digits=1))x more fusion power than heating. A real power plant."
        elseif Q < 15
            "**Q ≈ $(round(Q, digits=2))**: *good power plant*. ITER-class — enough gain to be useful."
        else
            "**Q ≈ $(round(Q, digits=2))**: *advanced fuel*. High-gain design — engineering is extreme."
        end
    end"""

new3 = """    # Resolve triangularity from the equilibrium (or NaN if not available)
    local delta_resolved = NaN
    try
        delta_resolved = dd.equilibrium.time_slice[1].boundary.triangularity
    catch
    end
    local nt_badge = ""
    if !isnan(delta_resolved) && delta_resolved < 0
        nt_badge = "  \\n🪞 **INVERTED-D (Negative Triangularity)** — δ = $(round(delta_resolved, digits=2)). No H-mode pedestal; turbulence suppressed by shaping."
    end
    local qtext = if isnan(Pfus) || isnan(Paux) || Paux < 1.0
        "**Q = ?**  Could not compute fusion gain from this run.$(nt_badge)"
    else
        Q = Pfus / Paux
        if Q < 0.5
            "**Q ≈ $(round(Q, digits=2))**: the plasma produces less than half as much fusion power as you pump in. *Science experiment*, not a power plant.$(nt_badge)"
        elseif Q < 1.5
            "**Q ≈ $(round(Q, digits=2))**: *scientific break-even*. Plasma makes about as much fusion power as heating. Impressive but not a power plant.$(nt_badge)"
        elseif Q < 5
            "**Q ≈ $(round(Q, digits=2))**: *gain*. Plasma makes $(round(Q, digits=1))x more fusion power than heating. A real power plant.$(nt_badge)"
        elseif Q < 15
            "**Q ≈ $(round(Q, digits=2))**: *good power plant*. ITER-class — enough gain to be useful.$(nt_badge)"
        else
            "**Q ≈ $(round(Q, digits=2))**: *advanced fuel*. High-gain design — engineering is extreme.$(nt_badge)"
        end
    end"""

if old3 not in src:
    print("ERROR: caption block old string not found", file=sys.stderr)
    sys.exit(1)

src = src.replace(old3, new3, 1)
print("OK: caption block patched")
with open(path, "w") as f:
    f.write(src)
print("DONE")
