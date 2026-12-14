#!/bin/bash
cd "$(dirname "$0")"
for n in P_TorresAux_1p4 P_ZhuD3NR_3p4 E_ringring_ZhuD3; do s=$(date +%s); echo START $n; matlab -sd "$(pwd -W)" -logfile results/$n.log -batch "$n" >/dev/null 2>&1; echo DONE $n exit=$? elapsed_s=$(( $(date +%s)-s )); done
echo ALL DONE
