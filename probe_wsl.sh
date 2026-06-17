#!/bin/bash
# Probe WSL state — find engine, server, previous outputs
echo "=== /home/lamkuenai/ ==="
ls -la /home/lamkuenai/ 2>&1 | head -20
echo ""
echo "=== /home/lamkuenai/fuse-sandbox-nt/ ==="
ls -la /home/lamkuenai/fuse-sandbox-nt/ 2>&1 | head -20
echo ""
echo "=== WSL outputs (latest 15 dirs) ==="
ls -lat /home/lamkuenai/fuse-sandbox-nt/outputs/ 2>&1 | head -20
echo ""
echo "=== WSL code/server/ ==="
ls -la /home/lamkuenai/fuse-sandbox-nt/code/server/ 2>&1 | head -20
echo ""
echo "=== Engine timestamp ==="
stat -c "%y  %s  %n" /home/lamkuenai/fuse_engine.jl 2>&1
echo ""
echo "=== Server pid ==="
ps aux 2>&1 | grep -E "fuse_server|run_nt_v" | grep -v grep
echo ""
echo "=== WSL last log files ==="
ls -lat /home/lamkuenai/*.log 2>&1 | head -5
