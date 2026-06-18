#!/bin/bash
export PATH=/home/lamkuenai/.venv/bin:$PATH
pip install pypdf 2>&1 | tail -3
python -c 'import pypdf; print("pypdf version:", pypdf.__version__)'