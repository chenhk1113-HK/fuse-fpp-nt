import sys
path = "/home/lamkuenai/fuse_sandbox.jl"
with open(path) as f:
    src = f.read()

# Patch 6: use ini.equilibrium.δ as the resolved-δ source for the badge
# (the dd.equilibrium read requires triangularity_lower to be populated, which fails
# in partial-state runs; ini.equilibrium.δ is the actual user-set value and always present)
old6 = """    # Resolve triangularity from the equilibrium (or NaN if not available)
    local delta_resolved = NaN
    try
        delta_resolved = dd.equilibrium.time_slice[1].boundary.triangularity
    catch
    end
    local nt_badge = ""
    if !isnan(delta_resolved) && delta_resolved < 0
        nt_badge = "  \\n🪞 **INVERTED-D (Negative Triangularity)** — δ = $(round(delta_resolved, digits=2)). No H-mode pedestal; turbulence suppressed by shaping."
    end"""

new6 = """    # Resolve triangularity: prefer the post-equilibrium value from the digest,
    # fall back to the slider-set value. Both should agree to ~0.005 for a converged run.
    local delta_resolved = NaN
    try
        delta_resolved = dd.equilibrium.time_slice[1].boundary.triangularity
    catch
    end
    if isnan(delta_resolved)
        try
            delta_resolved = ini.equilibrium.δ
        catch
        end
    end
    local nt_badge = ""
    if !isnan(delta_resolved) && delta_resolved < 0
        nt_badge = "  \\n🪞 **INVERTED-D (Negative Triangularity)** — δ = $(round(delta_resolved, digits=2)). No H-mode pedestal; turbulence suppressed by shaping."
    end"""

if old6 not in src:
    print("ERROR: delta_resolved old string not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(old6, new6, 1)
print("OK: delta_resolved fallback added")
with open(path, "w") as f:
    f.write(src)
print("DONE")
