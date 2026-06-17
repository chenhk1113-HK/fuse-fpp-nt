import sys
path = "/home/lamkuenai/fuse_sandbox.jl"
with open(path) as f:
    src = f.read()

# Patch 1: slider range
old1 = "    **Triangularity delta:**                    $(@bind delta PlutoUI.Slider(0.0:0.05:0.7; default=0.5, show_value=true))"
new1 = "    **Triangularity delta:**  (negative = Inverted-D / NT)   $(@bind delta PlutoUI.Slider(-0.7:0.05:0.7; default=0.5, show_value=true))"

if old1 not in src:
    print("ERROR: slider old string not found", file=sys.stderr)
    sys.exit(1)

src = src.replace(old1, new1, 1)
print("OK: slider patched")

with open(path, "w") as f:
    f.write(src)
print("DONE")
