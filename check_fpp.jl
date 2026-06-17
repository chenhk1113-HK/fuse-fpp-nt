using FUSE
ini, act = FUSE.case_parameters(:FPP)
println("FPP defaults: B0=", ini.equilibrium.B0, " T, ip=", ini.equilibrium.ip/1e6, " MA")
println("  R0=", ini.equilibrium.R0, " m")
println("  epsilon (a/R0)=", ini.equilibrium.ϵ, " => a=", ini.equilibrium.R0 * ini.equilibrium.ϵ, " m")
println("  kappa=", ini.equilibrium.κ, ", delta=", ini.equilibrium.δ)
println("  Z0=", ini.equilibrium.Z0)
