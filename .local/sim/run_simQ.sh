#!/bin/bash
cd "$(dirname "$0")"
for n in Q_ZhuD2NR Q_ZhuD2RC Q_ZhuD3NR Q_ZhuD3RC; do s=$(date +%s); echo START $n; matlab -sd "$(pwd -W)" -logfile results/$n.log -batch "$n" >/dev/null 2>&1; echo DONE $n exit=$? elapsed_s=$(( $(date +%s)-s )); done
echo ALL DONE
