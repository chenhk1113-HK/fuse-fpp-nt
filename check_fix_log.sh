#!/bin/bash
echo "=== Log: lines after '96% rendering' ==="
grep -A1 "96% rendering" /home/lamkuenai/run_fix_test_dn0p10.log
echo ""
echo "=== Log: lines after 'fail-safe' ==="
grep -A1 "fail-safe" /home/lamkuenai/run_fix_test_dn0p10.log
echo ""
echo "=== Log: lines mentioning Pfus / gather_result / WARN ==="
grep -E "Pfus|5x|five_x|5\.0|gather_result|WARN|Error|error" /home/lamkuenai/run_fix_test_dn0p10.log
echo ""
echo "=== Full tail of log ==="
tail -40 /home/lamkuenai/run_fix_test_dn0p10.log
