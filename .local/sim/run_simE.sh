#!/bin/bash
cd "$(dirname "$0")"
for n in E_ringbus_TorresMain_1p4 E_ringring_Torres_1p4 E_ringring_ZhuD2_1p4 E_ringring_ZhuD3; do s=$(date +%s); echo START $n; matlab -sd "$(pwd -W)" -logfile results/$n.log -batch "$n" >/dev/null 2>&1; echo DONE $n exit=$? elapsed_s=$(( $(date +%s)-s )); done
echo ALL DONE
