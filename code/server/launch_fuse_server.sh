#!/bin/bash
# Start the FUSE sandbox server
export PATH="$HOME/.juliaup/bin:$PATH"
cd /home/lamkuenai
exec python3 fuse_server.py
