using JSON, Printf

dirs = [
    "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_T2LENGYEL_FPP_b4.7_i8.0_dn0p10_ar0p0_lg",
    "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_T2LENGYEL_FPP_b4.7_i8.0_dn0p10_ar0p005_lg",
    "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_T2LENGYEL_FPP_b4.7_i8.0_dn0p10_ar0p01_lg",
    "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_T2LENGYEL_FPP_b4.7_i8.0_dn0p10_ne2pct_lg",
    "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_PT_FPP_b4.7_i8.0_dp0p30_ne2pct_lg",
]

keys = ["delta_resolved","ar_fraction","ne_fraction","Q","Pfus_MW","Paux_MW",
        "q_perp_peak_MWm2","q_par_peak_MWm2","wetted_area_m2","P_sol_to_target_MW",
        "lambda_q_mm","Prad_tot_MW","run_status"]

println()
println(rpad("Run", 50), " | ", join([rpad(k, 14) for k in keys]))
println("-"^200)
for d in dirs
    name = split(d, "/")[end]
    rp = joinpath(d, "fuse_result.json")
    if !isfile(rp)
        println(rpad(name, 50), " | (no result.json)")
        continue
    end
    rd = JSON.parsefile(rp)
    vals = String[]
    for k in keys
        v = get(rd, k, NaN)
        if v isa Float64
            if isnan(v)
                push!(vals, rpad("NaN", 14))
            elseif abs(v) < 0.01 && v != 0
                push!(vals, rpad(@sprintf("%.2e", v), 14))
            elseif abs(v) < 100
                push!(vals, rpad(@sprintf("%.3f", v), 14))
            else
                push!(vals, rpad(@sprintf("%.1f", v), 14))
            end
        else
            push!(vals, rpad(string(v), 14))
        end
    end
    println(rpad(name, 50), " | ", join(vals, " "))
end
println()
