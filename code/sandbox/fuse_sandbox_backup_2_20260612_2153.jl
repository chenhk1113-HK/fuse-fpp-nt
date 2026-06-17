### A Pluto.jl notebook ###
# v 1.0
using Markdown
using InteractiveUtils

# This Pluto notebook uses @bind for interactivity.
macro bind(def, element)
    quote
        local iv = try
            Base.loaded_modules[Base.PkgId(Base.UUID("6e696c72-6542-2067-7265-42206c756150"), "AbstractPlutoDingetjes")].Bonds.initial_value
        catch
            b -> missing
        end
        local el = $(esc(element))
        global $(esc(def)) = Core.applicable(Base.get, el) ? Base.get(el) : iv(el)
        el
    end
end

# ╔═╡ 11751c94-6dad-4648-be07-d11cfc9fea4f
md"""
# FUSE.jl — Fusion Reactor Sandbox

1. **Pick a machine** from the dropdown.
2. **Click 🚀 Run simulation** (~10 min first time).
3. **See the result**: tokamak cross-section, temperature profiles, key numbers.
4. **Tweak knobs** at the bottom and click **▶ Apply changes** to re-run.
"""

# ╔═╡ 76963e2b-2980-4c4a-8170-0a9b597d86bb
begin
    using FUSE
    println("FUSE loaded; version: ", pkgversion(FUSE))
end

# ╔═╡ bea52e77-1418-4b78-bb6d-cfe46a364796
md"""
## 1. Pick your machine
"""

# ╔═╡ 195f4e55-b53c-4bcd-b9ca-17de5188a7e7
import Pluto: UI

# ╔═╡ 1e81af1c-8fca-489b-934b-feffb39358cb
begin
    @bind machine UI.Select([
        "FPP"  => "FPP — Fusion Pilot Plant (default)",
        "ITER" => "ITER — International Tokamak",
        "ARC"  => "ARC — Affordable, Robust, Compact",
        "D3D"  => "D3D — DIII-D (general tokamak)",
        "STEP" => "STEP — UK's Spherical Tokamak",
    ])
    @bind run_btn UI.Button("🚀 Run simulation")
end

# ╔═╡ 27e56b12-8600-41bc-a106-a1f16cf2738e
md"""
## 2. Run the simulation
First run takes ~10 min. Re-runs with tweaks are ~9 min (full re-init).
"""

# ╔═╡ d8ec7955-a194-4f1b-8437-017a007d9d92
begin
    if run_btn === nothing
        md"_Click **🚀 Run simulation** above to start._"
    else
        t0 = time()
        println("→ Loading case: ", machine)
        ini, act = FUSE.case_parameters(Symbol(machine))
        println("  case_parameters: ", round(time()-t0, digits=1), "s")
        t1 = time()
        println("→ Initializing FUSE...")
        dd = FUSE.init(ini, act)
        println("  init: ", round(time()-t1, digits=1), "s")
        t2 = time()
        println("→ Running stationary plasma actor...")
        FUSE.ActorStationaryPlasma(dd, act)
        println("  actor: ", round(time()-t2, digits=1), "s")
        println("→ Total: ", round(time()-t0, digits=1), "s")
    end
end

# ╔═╡ b4bc5d44-cf82-4672-be02-d219d34acd2d
md"""
## 3. Results
"""

# ╔═╡ 590b9e91-c8e8-4db9-804f-3a8efe38d82f
md"""
### Tokamak cross-section
"""

# ╔═╡ af1c9d03-3202-41c2-8dd8-94f610be3fd9
begin
    using Plots
    FUSE.plot(dd.equilibrium; cx=true)
end

# ╔═╡ 7a914a67-b320-4dde-8656-9f228ad649d8
md"""
### Temperature profiles (Te and Ti vs plasma radius)
"""

# ╔═╡ 362d7ffc-aeb6-4ad7-8d2c-0aba20670f4a
begin
    rho = dd.core_profiles.profiles_1d.rho_tor_norm
    Te  = dd.core_profiles.profiles_1d.electrons.temperature
    Ti  = dd.core_profiles.profiles_1d.ion.temperature
    plot(rho, Te ./ 1e3; label="Te (electron, keV)", lw=2, xlabel="rho", ylabel="keV")
    plot!(rho, Ti ./ 1e3; label="Ti (ion, keV)", lw=2)
end

# ╔═╡ ffde6653-c351-47fa-bd0b-f34c9fc37ec5
md"""
### Key numbers
"""

# ╔═╡ ae65e45e-00ae-4565-b377-00320f3e0d07
begin
    capture = IOBuffer()
    FUSE.digest(dd; stdout=capture)
    md"```\n" * String(take!(capture)) * "\n```"
end

# ╔═╡ dcdefee7-f29e-4c71-9031-53d3cb7105b0
md"""
### What does this mean?
"""

# ╔═╡ f86e8a0e-f271-4b7f-88a6-99948f23b757
begin
    # Compute Q = Pfusion / Paux (layman-friendly caption)
    local Pfus = NaN
    local Paux = NaN
    try
        Pfus = dd.thermal_power.pfusion
    catch
    end
    try
        Paux = get(dd.core_sources, :electrons, :power_thermal, :total, 0.0) +
               get(dd.core_sources, :ion, :power_thermal, :total, 0.0)
    catch
    end

    local qtext = if isnan(Pfus) || isnan(Paux) || Paux < 1.0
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
    end
    md"""
    $(qtext)

    *(Pf = $(round(Pfus/1e6, digits=1)) MW, Paux = $(round(Paux/1e6, digits=1)) MW.)*
    """
end

# ╔═╡ 1d303b51-9b39-4a6e-94f7-9b53fa7eb407
md"""
## 4. Tweak knobs and re-run

Move sliders, then click **▶ Apply changes** (re-init + actor, ~9 min).
"""

# ╔═╡ e7fcbafb-7496-4135-8f2a-88e409c6988a
begin
    md"""
    **Plasma current Ip (MA):**                 $(@bind ip_target UI.Slider(3.0:0.5:20.0; default=8.0, show_value=true))

    **Toroidal field B0 (Tesla):**              $(@bind b0_target UI.Slider(1.0:0.1:15.0; default=4.7, show_value=true))

    **Heating power Paux (MW):**                $(@bind paux_target UI.Slider(0.0:5.0:250.0; default=90.0, show_value=true))

    **Elongation kappa:**                       $(@bind kappa UI.Slider(1.2:0.05:2.5; default=1.85, show_value=true))

    **Triangularity delta:**                    $(@bind delta UI.Slider(0.0:0.05:0.7; default=0.5, show_value=true))

    **Safety factor q95:**                      $(@bind q95_target UI.Slider(2.5:0.1:8.0; default=3.5, show_value=true))

    **D fuel fraction (T = 1 - D):**            $(@bind d_fraction UI.Slider(0.3:0.05:0.7; default=0.5, show_value=true))
    """
end

# ╔═╡ 7ca328a5-cbef-4b0a-8c13-c82c61cf84b5
@bind apply_btn UI.Button("▶ Apply changes")

# ╔═╡ 95614ff3-835d-49a7-bbef-72bd88ad1cfe
begin
    if apply_btn === nothing
        md"_Click **▶ Apply changes** to apply slider values._"
    else
        t0 = time()
        println("→ Re-initializing with new ini values...")
        ini, act = FUSE.case_parameters(Symbol(machine))
        ini.equilibrium.ip = ip_target * 1e6
        ini.equilibrium.B0 = b0_target
        ini.equilibrium.κ = kappa
        ini.equilibrium.δ = delta
        println("  case_parameters: ", round(time()-t0, digits=1), "s")
        t1 = time()
        dd = FUSE.init(ini, act)
        println("  init: ", round(time()-t1, digits=1), "s")
        # Apply heating power (live, post-init)
        try
            n = length(act.ActorSimpleEC.actuator)
            for k in 1:n
                act.ActorSimpleEC.actuator[k].power_launched = paux_target * 1e6 / n
            end
        catch
        end
        t2 = time()
        FUSE.ActorStationaryPlasma(dd, act)
        println("  actor: ", round(time()-t2, digits=1), "s")
        println("→ Total: ", round(time()-t0, digits=1), "s")
    end
end
