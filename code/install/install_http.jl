using Pkg
println("=== Installing HTTP and JSON ===")
Pkg.add(["HTTP", "JSON"])
using HTTP, JSON
println("HTTP ", pkgversion(HTTP))
println("JSON ", pkgversion(JSON))
println("=== DONE ===")
