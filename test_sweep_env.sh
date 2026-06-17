#!/bin/bash
# Verify date -d @epoch works (some WSL date versions don't support it)
echo "Test 1: date -d @1234567890"
date -d @1234567890 '+%Y-%m-%dT%H:%M:%S' 2>&1
echo "Test 2: python3 import json"
python3 -c "import json; print('OK')"
echo "Test 3: results dir writable"
mkdir -p /tmp/sweep_test && touch /tmp/sweep_test/x && rm -rf /tmp/sweep_test && echo "  WSL /tmp OK"
mkdir -p "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/sweep_test" && rmdir "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/sweep_test" && echo "  Windows outputs OK"
echo "Test 4: julia binary exists"
ls -la /home/lamkuenai/.juliaup/bin/julia 2>&1
echo "Test 5: engine file exists & is recent"
stat -c "%y  %s" /home/lamkuenai/fuse_engine.jl
