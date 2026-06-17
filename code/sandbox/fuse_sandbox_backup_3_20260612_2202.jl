### A Pluto.jl notebook ###
# v 1.0
using Markdown
using InteractiveUtils

# This Pluto notebook uses @bind for interactivity. When running this notebook outside of Pluto, the following 'mock version' of @bind gives bound variables a default value (instead of an error).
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

# ╔═╡ 3e0c8d05-6465-477a-8f87-14607a14cedd
md"""
# FUSE.jl — Fusion Reactor Sandbox

1. **Pick a machine** from the dropdown.
2. **Click 🚀 Run simulation** (~10 min first time).
3. **See the result**: tokamak cross-section, temperature profiles, key numbers.
4. **Tweak knobs** at the bottom and click **▶ Apply changes** to re-run.
"""

# ╔═╡ 135152f6-ec4b-4ef5-ad51-c9fff154fb82
begin
    using FUSE
    println("FUSE loaded; version: ", pkgversion(FUSE))
end

# ╔═╡ 85faeda8-15a4-4d54-ba34-5f825dec8d86
md"""
## 1. Pick your machine
"""

# ╔═╡ 155da533-51c9-4812-a20e-ff2333592362
# Import PlutoUI (the widget package, separate from Pluto itself in v1.0+)
using PlutoUI

# ╔═╡ df093121-674e-462a-b123-5e5c724de1d4
begin
    @bind machine PlutoUI.Select([
        "FPP"  => "FPP — Fusion Pilot Plant (default)",
        "ITER" => "ITER — International Tokamak",
        "ARC"  => "ARC — Affordable, Robust, Compact",
        "D3D"  => "D3D — DIII-D (general tokamak)",
        "STEP" => "STEP — UK's Spherical Tokamak",
    ])
    @bind run_btn PlutoUI.Button("🚀 Run simulation")
end

# ╔═╡ faf748e6-18a0-4514-b112-1c56f7102a38
md"""
## 2. Run the simulation
First run takes ~10 min. Re-runs with tweaks are ~9 min (full re-init).
"""

# ╔═╡ 33f80fa2-c575-4e98-a2f9-d7de59b6a026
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

# ╔═╡ 3efedd31-1937-49a6-8dc8-0f1f952207a4
md"""
## 3. Results
"""

# ╔═╡ 16b1881a-159e-44c1-9489-b63bda3b21e3
md"""
### Tokamak cross-section
"""

# ╔═╡ 1cf1eb00-1135-4419-9ba6-1da17d231029
begin
    using Plots
    FUSE.plot(dd.equilibrium; cx=true)
end

# ╔═╡ 4ae1f11c-ccc8-4095-99fc-bc9b2e7b16ef
md"""
### Temperature profiles (Te and Ti vs plasma radius)
"""

# ╔═╡ d0737762-6d45-4a22-8e4a-153dc513843a
begin
    rho = dd.core_profiles.profiles_1d.rho_tor_norm
    Te  = dd.core_profiles.profiles_1d.electrons.temperature
    Ti  = dd.core_profiles.profiles_1d.ion.temperature
    plot(rho, Te ./ 1e3; label="Te (electron, keV)", lw=2, xlabel="rho", ylabel="keV")
    plot!(rho, Ti ./ 1e3; label="Ti (ion, keV)", lw=2)
end

# ╔═╡ d8ca9543-fac8-4b7a-bf78-23d5cc78bcc6
md"""
### Key numbers
"""

# ╔═╡ 91b21673-768a-4481-be99-122600293b01
begin
    capture = IOBuffer()
    FUSE.digest(dd; stdout=capture)
    md"```\n" * String(take!(capture)) * "\n```"
end

# ╔═╡ 21cae4c0-9989-4e81-bb4d-7873a21031b7
md"""
### What does this mean?
"""

# ╔═╡ 1ccdb1ea-2136-4033-b9f0-15bd62e31acb
begin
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

# ╔═╡ a6d13d92-5ddc-4518-9821-12c77410ba25
md"""
## 4. Tweak knobs and re-run

Move sliders, then click **▶ Apply changes** (re-init + actor, ~9 min).
"""

# ╔═╡ 97c1d9ff-4917-4d0d-9445-0462f6891125
begin
    md"""
    **Plasma current Ip (MA):**                 $(@bind ip_target PlutoUI.Slider(3.0:0.5:20.0; default=8.0, show_value=true))

    **Toroidal field B0 (Tesla):**              $(@bind b0_target PlutoUI.Slider(1.0:0.1:15.0; default=4.7, show_value=true))

    **Heating power Paux (MW):**                $(@bind paux_target PlutoUI.Slider(0.0:5.0:250.0; default=90.0, show_value=true))

    **Elongation kappa:**                       $(@bind kappa PlutoUI.Slider(1.2:0.05:2.5; default=1.85, show_value=true))

    **Triangularity delta:**                    $(@bind delta PlutoUI.Slider(0.0:0.05:0.7; default=0.5, show_value=true))

    **Safety factor q95:**                      $(@bind q95_target PlutoUI.Slider(2.5:0.1:8.0; default=3.5, show_value=true))

    **D fuel fraction (T = 1 - D):**            $(@bind d_fraction PlutoUI.Slider(0.3:0.05:0.7; default=0.5, show_value=true))
    """
end

# ╔═╡ ae859645-c3a8-415b-b1fa-56c2ea7d671f
@bind apply_btn PlutoUI.Button("▶ Apply changes")

# ╔═╡ 87ba1708-99ff-4047-b6c7-0f834149ffe0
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
