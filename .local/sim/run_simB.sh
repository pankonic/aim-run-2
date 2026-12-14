#!/bin/bash
cd "$(dirname "$0")"
for i in $(seq 1 10); do s=$(date +%s); echo START $i; matlab -sd "$(pwd -W)" -logfile results/SB_$i.log -batch "run_cases=$i; dint_r" >/dev/null 2>&1; echo DONE $i exit=$? elapsed_s=$(( $(date +%s)-s )); done
echo ALL DONE
