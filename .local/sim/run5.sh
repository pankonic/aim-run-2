cd "$(dirname "$0")"
for n in pulley_zhuNR_1p8_g2_t750 pulley_zhuNR_3p4_g2_t750 pulley_zhuRC_1p5_g2_t750 pulley_zhuRC_1p8_g2_t750; do s=$(date +%s); echo START $n; matlab -sd "$(pwd -W)" -logfile results/$n.log -batch "$n" >/dev/null 2>&1; echo DONE $n exit=$? elapsed_s=$(( $(date +%s)-s )); done
