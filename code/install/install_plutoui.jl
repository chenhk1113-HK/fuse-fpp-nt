using Pkg
println("=== Installing PlutoUI ===")
t = time()
Pkg.add("PlutoUI")
println("PlutoUI added in ", round(time()-t, digits=1), "s")
using PlutoUI
println("PlutoUI loaded; module path: ", pathof(PlutoUI))
println("=== Verifying widgets exist ===")
println("  PlutoUI.Button: ", isdefined(PlutoUI, :Button))
println("  PlutoUI.Slider: ", isdefined(PlutoUI, :Slider))
println("  PlutoUI.Select: ", isdefined(PlutoUI, :Select))
println("=== DONE ===")
