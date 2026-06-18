#!/usr/bin/env python3
"""Rebuild outputs/v1.0.0_bundle.zip from outputs/v1.0.0/"""
import zipfile, os, sys

ZIP_OUT = sys.argv[1] if len(sys.argv) > 1 else "v1.0.0_bundle.zip"
ROOT_NAME = "v1.0.0"
ROOT_DIR = ROOT_NAME

n = 0
with zipfile.ZipFile(ZIP_OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for dp, dn, fn in os.walk(ROOT_DIR):
        for f in fn:
            fp = os.path.join(dp, f)
            rp = os.path.relpath(fp, os.path.dirname(ROOT_DIR))
            z.write(fp, rp)
            n += 1

# Verify
with zipfile.ZipFile(ZIP_OUT) as z:
    entries = z.namelist()
print(f"Wrote {ZIP_OUT} with {n} files ({len(entries)} entries in zip)")
print(f"Size: {os.path.getsize(ZIP_OUT)} bytes")