#!/bin/bash
echo "=== Symbol names for Palpha, Pfusion, Prad in extract.jl ==="
grep -n -E 'ExtractLibFunction.*Pfus|ExtractLibFunction.*Palpha|ExtractLibFunction.*P|ExtractLibFunction.*:Q|ExtractLibFunction.*Prad|ExtractLibFunction.*:Pheat' /home/lamkuenai/.julia/packages/IMAS/GNA9N/src/extract/extract.jl | head -20
