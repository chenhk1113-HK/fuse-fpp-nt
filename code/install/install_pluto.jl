using Pkg
println("=== Installing Pluto ===")
t = time()
Pkg.add("Pluto")
println("Pluto added in ", round(time()-t, digits=1), "s")
println("=== Precompiling Pluto and its deps ===")
using Pluto
println("Pluto loaded OK; version: ", pkgversion(Pluto))
println("=== DONE ===")
