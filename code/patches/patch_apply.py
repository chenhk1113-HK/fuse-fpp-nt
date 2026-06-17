import sys
path = "/home/lamkuenai/fuse_sandbox.jl"
with open(path) as f:
    src = f.read()

# Patch 2: in the apply block, after `ini.equilibrium.δ = delta`, add NT-handling logic
old2 = """        ini.equilibrium.κ = kappa
        ini.equilibrium.δ = delta
        println("  case_parameters: ", round(time()-t0, digits=1), "s")"""
new2 = """        ini.equilibrium.κ = kappa
        ini.equilibrium.δ = delta
        # Negative Triangularity (Inverted-D) handling: lower H98 target via flux-matcher scaling
        if delta < 0
            try
                act.ActorFluxMatcher.scale_turbulence_law = :h98
                act.ActorFluxMatcher.scale_turbulence_value = 1.25
                println("  [NT] delta=$(delta) < 0 -> Inverted-D: H98 target = 1.25 (L-mode-like, no pedestal)")
            catch e
                println("  [NT] WARN: could not set H98 scaling: ", e)
            end
        end
        println("  case_parameters: ", round(time()-t0, digits=1), "s")"""

if old2 not in src:
    print("ERROR: apply block old string not found", file=sys.stderr)
    sys.exit(1)

src = src.replace(old2, new2, 1)
print("OK: apply block patched")
with open(path, "w") as f:
    f.write(src)
print("DONE")
