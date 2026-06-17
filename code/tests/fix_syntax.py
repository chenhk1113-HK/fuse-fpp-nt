
# Read
with open('/home/lamkuenai/fuse_sandbox.jl') as f:
    s = f.read()

# The exact line that breaks Julia 1.12
old = '    Pfus = try dd.thermal_power.pfusion catch; NaN end\n'
new = '    Pfus = try\n        dd.thermal_power.pfusion\n    catch\n        NaN\n    end\n'
assert s.count(old) == 1, f"expected exactly 1 match, got {s.count(old)}"
s = s.replace(old, new)

with open('/home/lamkuenai/fuse_sandbox.jl', 'w') as f:
    f.write(s)

print("replaced; new file size:", len(s))
print("---verify line 149 area---")
for i, line in enumerate(s.split('\n')[145:165], start=146):
    print(f"{i:4d}: {line}")
