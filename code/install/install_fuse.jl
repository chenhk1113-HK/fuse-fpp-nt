using Pkg

println("=== Adding FuseRegistry ===")
t = time()
Pkg.Registry.add(RegistrySpec(url="https://github.com/ProjectTorreyPines/FuseRegistry.jl.git"))
println("FuseRegistry added in ", round(time()-t, digits=1), "s")
println()

println("=== Ensuring General registry ===")
t = time()
try
    Pkg.Registry.add("General")
catch e
    println("General already present or error handled: ", typeof(e))
end
println("General step took ", round(time()-t, digits=1), "s")
println()

println("=== Installing FUSE (this is the long one) ===")
t = time()
Pkg.add("FUSE")
println("Pkg.add FUSE done in ", round(time()-t, digits=1), "s")
println("=== INSTALL DONE ===")
