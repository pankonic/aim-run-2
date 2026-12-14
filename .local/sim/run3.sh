cd "$(dirname "$0")"
for n in ringbus_zhuRC_1p5_t750 ringbus_zhuRC_1p8_t750 ringbus_torres2_main_t750 ringbus_torres2_aux_t750 ringring_torres2_t750; do s=$(date +%s); echo START $n; matlab -sd "$(pwd -W)" -logfile results/$n.log -batch "$n" >/dev/null 2>&1; echo DONE $n exit=$? elapsed_s=$(( $(date +%s)-s )); done
