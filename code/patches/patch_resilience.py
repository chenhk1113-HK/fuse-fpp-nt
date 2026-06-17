import sys
path = "/home/lamkuenai/fuse_sandbox.jl"
with open(path) as f:
    src = f.read()

# Patch 4: wrap the ActorStationaryPlasma call in try/catch so partial NT runs still show
old4 = """        t2 = time()
        FUSE.ActorStationaryPlasma(dd, act)
        println("  actor: ", round(time()-t2, digits=1), "s")
        println("→ Total: ", round(time()-t0, digits=1), "s")"""

new4 = """        t2 = time()
        try
            FUSE.ActorStationaryPlasma(dd, act)
            println("  actor: ", round(time()-t2, digits=1), "s")
        catch actor_err
            println("  actor FAILED (partial state preserved): ", typeof(actor_err), " — ", first(sprint(showerror, actor_err), 200))
            if delta < 0
                println("  [NT] Inverted-D frequently hits MHD/current-profile limits. The equilibrium & sources may have run; transport may have stopped early.")
                println("  [NT] Try: lower κ to 1.5-1.6, raise B0 to 6-8 T, or raise q95_target slider (NOTE: q95 slider is currently ignored by the apply block — known sandbox bug).")
            end
        end
        println("→ Total: ", round(time()-t0, digits=1), "s")"""

if old4 not in src:
    print("ERROR: actor-call old string not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(old4, new4, 1)
print("OK: actor try/catch added")

# Patch 5: Pfus fallback to dd.bop.pfusion when thermal_power is empty
old5 = """    local Pfus = NaN
    local Paux = NaN
    try
        Pfus = dd.thermal_power.pfusion
    catch
    end
    try
        Paux = get(dd.core_sources, :electrons, :power_thermal, :total, 0.0) +
               get(dd.core_sources, :ion, :power_thermal, :total, 0.0)
    catch
    end"""

new5 = """    local Pfus = NaN
    local Paux = NaN
    try
        Pfus = dd.thermal_power.pfusion
    catch
    end
    if isnan(Pfus) || Pfus == 0
        try
            Pfus = dd.bop.pfusion
        catch
        end
    end
    try
        Paux = get(dd.core_sources, :electrons, :power_thermal, :total, 0.0) +
               get(dd.core_sources, :ion, :power_thermal, :total, 0.0)
    catch
    end
    if isnan(Paux) || Paux == 0
        # Fallback: Paux from EC actuators (sum of power_launched)
        try
            Paux = sum([a.power_launched for a in act.ActorSimpleEC.actuator])
        catch
        end
    end"""

if old5 not in src:
    print("ERROR: Pfus fallback old string not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(old5, new5, 1)
print("OK: Pfus/Paux fallbacks added")

with open(path, "w") as f:
    f.write(src)
print("DONE")
