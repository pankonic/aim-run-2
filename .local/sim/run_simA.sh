#!/bin/bash
cd "$(dirname "$0")"
for i in $(seq 1 15); do s=$(date +%s); echo START $i; matlab -sd "$(pwd -W)" -logfile results/SA_$i.log -batch "run_cases=$i; dint_w" >/dev/null 2>&1; echo DONE $i exit=$? elapsed_s=$(( $(date +%s)-s )); done
echo ALL DONE
