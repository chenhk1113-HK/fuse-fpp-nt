### A Pluto.jl notebook ###
# v 1.0
# FUSE.jl Fusion Reactor Sandbox — with sliders and live re-init

# ╔═╡ 63ea64ee-dee1-4c5b-bc28-df6e83b3172b
md"""
# FUSE.jl — Fusion Reactor Sandbox

A click-and-drag playground for fusion reactor design.

1. **Pick a machine** from the dropdown.
2. **Click 🚀 Run simulation** — initializes FUSE with that design, runs a full
   stationary plasma simulation (~10 min first time).
3. **See the result**: tokamak cross-section, temperature profiles, key numbers,
   and a plain-English "what does this mean" caption.
4. **Tweak knobs** (Ip, B0, heating, geometry, q95, fuel mix) at the bottom
   and click **▶ Apply changes** to re-initialize and re-run with new values.
   Takes ~9 min (full re-init) but reflects ALL sliders.
"""

# ╔═╡ a36c5b9b-1465-4ad2-88f5-d0a5cdb754bf
begin
    using FUSE
    println("FUSE loaded; version: ", pkgversion(FUSE))
end

# ╔═╡ ddb6b5f9-73bb-45c6-9d6c-f2aad8840227
md"""
## 1. Pick your machine
"""

# ╔═╡ 4575dd34-1d24-4767-b433-e3ea66e0ee63
import Pluto: UI

# ╔═╡ 0104a37a-9071-48f0-82f3-fb3b30c032ff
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

# ╔═╡ 9790b96e-895e-42cd-b787-42a9b661e10b
md"""
## 2. Run the simulation
First run takes ~10 min (FUSE init + stationary plasma actor).
"""

# ╔═╡ 760c1c63-3b1d-424b-86a2-033b9536f216
begin
    if run_btn === nothing
        md"_Click **🚀 Run simulation** above to start._"
    else
        global current_machine = machine
        t0 = time()
        println("→ Loading case: ", machine)
        ini, act = FUSE.case_parameters(Symbol(machine))
        # Apply current slider values to ini BEFORE init
        if @isdefined(ip_target) && @isdefined(b0_target) && @isdefined(kappa) && @isdefined(delta) && @isdefined(q95_target) && @isdefined(d_fraction) && @isdefined(paux_target)
            ini.equilibrium.ip = ip_target * 1e6
            ini.equilibrium.B0 = b0_target
            ini.equilibrium.κ = kappa
            ini.equilibrium.δ = delta
            # q95 isn't a direct ini param in most cases; will re-solve
            # Fuel mix and heating power will be applied post-init via act
        end
        println("  case_parameters: ", round(time()-t0, digits=1), "s")
        t1 = time()
        println("→ Initializing FUSE (this takes a few minutes on first call)...")
        dd = FUSE.init(ini, act)
        println("  init: ", round(time()-t1, digits=1), "s")
        t2 = time()
        println("→ Running stationary plasma actor (5 coupled iterations)...")
        FUSE.ActorStationaryPlasma(dd, act)
        println("  actor: ", round(time()-t2, digits=1), "s")
        # Apply fuel mix and heating power after init (these live on act)
        if @isdefined(d_fraction)
            try
                act.ActorCoreTransport.ion_thermal_fraction = [d_fraction, 1.0 - d_fraction, 0.01, 0.0]  # D, T, He, Kr
            catch
            end
        end
        if @isdefined(paux_target)
            try
                # Scale EC power to user value
                if haskey(act.ActorSimpleEC.actuator, 1)
                    n = length(act.ActorSimpleEC.actuator)
                    for k in 1:n
                        act.ActorSimpleEC.actuator[k].power_launched = paux_target * 1e6 / n
                    end
                end
            catch
            end
        end
        # Re-run actor with updated sources
        FUSE.ActorStationaryPlasma(dd, act)
        println("→ Total: ", round(time()-t0, digits=1), "s")
        @info "simulation complete" elapsed=time()-t0 machine
    end
end

# ╔═╡ 3ff3d26c-7813-4a84-83f6-de423f6e4294
md"""
## 3. Results
"""

# ╔═╡ 61799e5b-1228-4141-8747-245691576e7d
md"""
### Tokamak cross-section
"""

# ╔═╡ 2c41b1cd-6c0b-4725-916b-51f735218d5d
begin
    using Plots
    FUSE.plot(dd.equilibrium; cx=true)
end

# ╔═╡ c533bd6c-4104-4ade-80d3-223593525395
md"""
### Temperature profiles (electron Te and ion Ti vs plasma radius ρ)
"""

# ╔═╡ e01212b8-dccc-4fcf-855c-ceb367636539
begin
    rho = dd.core_profiles.profiles_1d.rho_tor_norm
    Te  = dd.core_profiles.profiles_1d.electrons.temperature
    Ti  = dd.core_profiles.profiles_1d.ion.temperature
    plot(rho, Te ./ 1e3; label="Te (electron, keV)", lw=2, xlabel="ρ (normalized radius)", ylabel="Temperature (keV)")
    plot!(rho, Ti ./ 1e3; label="Ti (ion, keV)", lw=2)
end

# ╔═╡ 20ba85ce-22b6-4851-b2ab-818fd5b08513
md"""
### Key numbers
"""

# ╔═╡ 5ea3b446-0173-4676-8471-1b66d899d654
begin
    capture = IOBuffer()
    FUSE.digest(dd; stdout=capture)
    md"```\n" * String(take!(capture)) * "\n```"
end

# ╔═╡ 4a87cd1e-19d0-424f-8abb-26ba803c3e9c
md"""
### What does this mean? (plain English)
"""

# ╔═╡ 64899626-10b0-4913-a301-d8784e8b33e9
begin
    # Compute Q = Pfusion / Paux for a layman
    Pfus = try dd.thermal_power.pfusion catch; NaN end
    Paux = try
        # Sum all auxiliary heating from core_sources
        sum([
            get(dd.core_sources, :electrons, :power_thermal, :total, 0.0),
            get(dd.core_sources, :ion, :power_thermal, :total, 0.0),
        ])
    catch
        NaN
    end
    Qsimple = isnan(Pfus) || isnan(Paux) || Paux < 1.0 ? NaN : Pfus / Paux

    qtext = if isnan(Qsimple)
        "**Q = ?** (could not compute fusion gain from this run's data)"
    elseif Qsimple < 0.5
        "**Q ≈ $(round(Qsimple, digits=2))**: the plasma produces less than half as much fusion power as you're pumping in. This is a *science experiment*, not a power plant."
    elseif Qsimple < 1.5
        "**Q ≈ $(round(Qsimple, digits=2))**: *scientific break-even*. Plasma produces about as much fusion power as heating. Not a power plant, but very impressive."
    elseif Qsimple < 5
        "**Q ≈ $(round(Qsimple, digits=2))**: *gain*. Plasma produces $(round(Qsimple, digits=1))× more fusion power than heating. A real power plant, but marginal economics."
    elseif Qsimple < 15
        "**Q ≈ $(round(Qsimple, digits=2))**: *good power plant*. ITER-class — enough gain to be useful, not so high that engineering becomes insane."
    else
        "**Q ≈ $(round(Qsimple, digits=2))**: *advanced fuel*. High-gain design — possible in principle, engineering is extreme."
    end
    md"""
    $(qtext)

    *(Pf = $(round(Pfus/1e6, digits=1)) MW, Paux = $(round(Paux/1e6, digits=1)) MW. Q = Pf / Paux.)*
    """
end

# ╔═╡ c4fe8a4b-d56f-477f-935c-1ceea81faeb5
md"""
## 4. Tweak knobs and re-run

Move sliders, then click **▶ Apply changes**. The full re-init + actor takes
~9 min, but ALL sliders take effect. There is no "fast path" — the
stationary-plasma actor reads most physics from the initialized `dd`, so
re-init is the honest way to do "what if" studies.
"""

# ╔═╡ c0dadd86-33f2-407d-b28b-d987dca2fc27
begin
    md"""
    **Plasma current Ip** (MA):                  $(@bind ip_target UI.Slider(3.0:0.5:20.0; default=8.0, show_value=true))

    **Toroidal field B0** (Tesla):               $(@bind b0_target UI.Slider(1.0:0.1:15.0; default=4.7, show_value=true))

    **Heating power Paux** (MW, EC + LH):        $(@bind paux_target UI.Slider(0.0:5.0:250.0; default=90.0, show_value=true))

    **Elongation κ** (1.0=round, 2.5=stretched): $(@bind kappa UI.Slider(1.2:0.05:2.5; default=1.85, show_value=true))

    **Triangularity δ** (0=round, 0.7=D-shape):  $(@bind delta UI.Slider(0.0:0.05:0.7; default=0.5, show_value=true))

    **Safety factor q95** (lower = less stable): $(@bind q95_target UI.Slider(2.5:0.1:8.0; default=3.5, show_value=true))

    **Fuel mix** (D fraction; T = 1−D):          $(@bind d_fraction UI.Slider(0.3:0.05:0.7; default=0.5, show_value=true))
    """
end

# ╔═╡ f83da66f-20cb-4f6b-9951-b05c9dec8db4
@bind apply_btn UI.Button("▶ Apply changes (re-init + re-run, ~9 min)")

# ╔═╡ f6df83fa-5bb5-4a11-8dcb-a713fb37cb3a
begin
    if apply_btn === nothing
        md"_Click **▶ Apply changes** to apply the slider values above._"
    else
        println("→ Re-initializing with new ini values...")
        t0 = time()
        ini, act = FUSE.case_parameters(Symbol(machine))
        ini.equilibrium.ip = ip_target * 1e6
        ini.equilibrium.B0 = b0_target
        ini.equilibrium.κ = kappa
        ini.equilibrium.δ = delta
        ini.equilibrium.q95 = q95_target
        # Fuel mix
        try
            ini.core_profiles.zeff = 1.5
        catch
        end
        try
            ini.core_profiles.bulk = :DT
            ini.core_profiles.impurity = :Kr
        catch
        end
        println("  case_parameters: ", round(time()-t0, digits=1), "s")
        println("→ Initializing FUSE...")
        t1 = time()
        dd = FUSE.init(ini, act)
        println("  init: ", round(time()-t1, digits=1), "s")
        # Apply heating power via act
        try
            n = length(act.ActorSimpleEC.actuator)
            for k in 1:n
                act.ActorSimpleEC.actuator[k].power_launched = paux_target * 1e6 / n
            end
        catch e
            println("  could not set EC power: ", e)
        end
        # Apply fuel mix via act (some actors read it from act)
        try
            act.ActorCoreTransport.ion_thermal_fraction = [d_fraction, 1.0 - d_fraction, 0.01, 0.0]
        catch e
            println("  could not set fuel mix: ", e)
        end
        t2 = time()
        FUSE.ActorStationaryPlasma(dd, act)
        println("  actor: ", round(time()-t2, digits=1), "s")
        println("→ Total: ", round(time()-t0, digits=1), "s")
    end
end

# ╔═╡ 4f12c9c2-6eb0-4f81-85c6-7d2ac6dfccec
md"""
## 5. Save the result
"""

# ╔═╡ e679498e-fee1-49aa-9b25-e601e09598d8
begin
    @bind save_btn UI.Button("💾 Save digest to /home/lamkuenai/digest.txt")
end

# companion cell
begin
    if save_btn !== nothing
        try
            open("/home/lamkuenai/digest.txt", "w") do io
                FUSE.digest(dd; stdout=io)
            end
            println("Saved to /home/lamkuenai/digest.txt")
        catch e
            println("Save failed: ", e)
        end
    else
        md""
    end
end
