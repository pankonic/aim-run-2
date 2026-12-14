cd "$(dirname "$0")"
while [ $(grep -c DONE results/run3.out) -lt 5 ]; do sleep 15; done
for n in ringbus_torres2pub_main_t750 ringbus_torres2pub_aux_t750 ringring_torres2pub_t750 ringbus_torres1pub_main_t750 ringbus_torres1pub_aux_t750 ringring_torres1pub_t750; do s=$(date +%s); echo START $n; matlab -sd "$(pwd -W)" -logfile results/$n.log -batch "$n" >/dev/null 2>&1; echo DONE $n exit=$? elapsed_s=$(( $(date +%s)-s )); done
