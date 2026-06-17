#!/bin/bash
echo "=== Any julia / run_nt procs still alive? ==="
ps aux 2>&1 | grep -E "julia|run_nt" | grep -v grep
echo ""
echo "=== /tmp/fuse_* stale? ==="
ls -la /tmp/fuse_* 2>&1
echo ""
echo "=== Server health (HTTP) ==="
curl -s --max-time 3 http://127.0.0.1:8080/health 2>&1 | head -5 || echo "  (server not responding on /health)"
echo ""
echo "=== Server health (root) ==="
curl -s --max-time 3 http://127.0.0.1:8080/ 2>&1 | head -5 || true
echo ""
echo "=== Time check ==="
date '+%Y-%m-%d %H:%M:%S %Z'
