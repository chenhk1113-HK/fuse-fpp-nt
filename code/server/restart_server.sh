#!/bin/bash
# Restart the FUSE server cleanly
pkill -f fuse_server.py 2>/dev/null
sleep 2
nohup python3 /home/lamkuenai/fuse_server.py > /home/lamkuenai/server.log 2>&1 &
echo "started PID=$!"
sleep 2
echo "=== server status ==="
ps -ef | grep fuse_server | grep -v grep
echo "=== server log tail ==="
tail -10 /home/lamkuenai/server.log 2>/dev/null
