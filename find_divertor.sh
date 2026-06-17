#!/bin/bash
echo "=== FUSE actor directory ==="
find /home/lamkuenai/.julia/packages/FUSE -type d -name "actors" 2>/dev/null | head -5
echo ""
echo "=== FUSE divertor actor ==="
find /home/lamkuenai/.julia/packages/FUSE -name "*divertor*" -o -name "*Divertor*" 2>/dev/null | head -10
echo ""
echo "=== FUSE actor subdirs ==="
ls /home/lamkuenai/.julia/packages/FUSE/lR86C/src/actors/ 2>/dev/null
