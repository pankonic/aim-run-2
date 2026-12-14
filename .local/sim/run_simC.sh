#!/bin/bash
cd "$(dirname "$0")"
for n in C_ZhuD2NR C_ZhuD2RC C_ZhuD3NR C_ZhuD3RC; do s=$(date +%s); echo START $n; matlab -sd "$(pwd -W)" -logfile results/$n.log -batch "$n" >/dev/null 2>&1; echo DONE $n exit=$? elapsed_s=$(( $(date +%s)-s )); done
echo ALL DONE
