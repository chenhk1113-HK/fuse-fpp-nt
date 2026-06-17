#!/bin/bash
export PATH=/home/lamkuenai/.venv/bin:$PATH
pip install pygments 2>&1 | tail -3
