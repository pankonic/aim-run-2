#!/bin/bash
# Generates parameter-edited copies of the owner's study scripts (originals untouched).
SRC="/d/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion"
WINSRC='D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'
cd "$(dirname "$0")"
HDR="%% [LOCAL COPY] added: solver path + results folder\naddpath('$WINSRC'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);"
# mk <src> <dst> <anchor-line-regex> <sed-expr>...
mk() { src=$1; dst=$2; anchor=$3; shift 3
  args=(); for e in "$@"; do args+=(-e "$e"); done
  sed -E "${args[@]}" -e "/$anchor/a\
$HDR" "$SRC/$src" > "$dst"; }

mk test_dispersion_Dint.m dint_h750.m '^clearvars -except' \
 "s/^(    'Torres_main_1p8',    227.26e-6,  1800e-9,   )740e-9/\1750e-9/" \
 "s/^(    'Torres_aux_1p8',      23.36e-6,  1800e-9,   )740e-9/\1750e-9/" \
 "s/786e-9/750e-9/" \
 "s/^(    'Zhu_RC_1p5',.*)$/\1\n    'Zhu_RC_1p8_h750',       255.9e-6,   1800e-9,   750e-9,   1550e-9/" \
 "34,39s/^(    '[A-Za-z0-9_]+)'/\1_h750'/"

RB="test_ring_bus_coupling_vs_gap.m"
mk $RB ringbus_torres_main_h750.m '^clear; close all;' \
 's/^(ring.height = )740e-9/\1750e-9/' \
 "s/ring_bus_coupling_vs_gap.csv/ringbus_torres_main_h750.csv/" "s/figure_ring_bus_Qe/figure_ringbus_torres_main_h750/" \
 's/^(gaps = )\(0.2:0.1:0.8\)/\1(0.2:0.1:1.0)/'
mk $RB ringbus_torres_aux_h750.m '^clear; close all;' \
 's/^(ring.height = )740e-9/\1750e-9/' 's/^(ring.R      = )227.26e-6/\123.36e-6/' \
 's/^(gaps = )\(0.2:0.1:0.8\)/\1(0.4:0.1:1.0)/' 's/^(Qi   = )14e6/\10.6e6/' \
 "s/ring_bus_coupling_vs_gap.csv/ringbus_torres_aux_h750.csv/" "s/figure_ring_bus_Qe/figure_ringbus_torres_aux_h750/"
mk $RB ringbus_torres_bus2_h750.m '^clear; close all;' \
 's/^(ring.height = )740e-9/\1750e-9/' \
 's/^(gaps = )\(0.2:0.1:0.8\)/\1(0.6:0.1:1.4)/' \
 "s/ring_bus_coupling_vs_gap.csv/ringbus_torres_bus2_h750.csv/" "s/figure_ring_bus_Qe/figure_ringbus_torres_bus2_h750/"

PU="test_pulley_coupling_vs_gap.m"
pu() { tag=$1; R=$2; w=$3; bw=$4; qe=$5; qi=$6
 mk $PU pulley_$tag.m '^clear; close all;' \
 "s/^(ring.R = )255.9e-6;  ring.width = 1500e-9;  ring.height = 786e-9;/\1${R}e-6;  ring.width = ${w}e-9;  ring.height = 750e-9;/" \
 "s/^(bus_widths = )\(0.8:0.1:1.4\)/\1$bw/" \
 "s/^(Qi         = )6.75e6/\1$qi/" "s/^(Qe_target  = )0.38e6/\1$qe/" \
 "s/pulley_coupling.mat/pulley_$tag.mat/" "s/figure_pulley_coupling/figure_pulley_$tag/"; }
pu zhuNR_1p8_h750 233.0 1800 "(0.8:0.1:1.4)" 3.81e6 6.48e6
pu zhuNR_3p4_h750 233.0 3400 "(1.4:0.2:2.6)" 3.29e6 20.64e6
pu zhuRC_1p5_h750 255.9 1500 "(0.8:0.1:1.4)" 0.38e6 6.75e6
pu zhuRC_1p8_h750 255.9 1800 "(0.9:0.1:1.5)" 0.25e6 6.67e6

RR="test_ring_ring_coupling_vs_gap_TORRES.m"
rr() { tag=$1; shift; mk $RR ringring_$tag.m '^clear; close all;' "$@" \
 "s/ring_ring_coupling_vs_gap(\.csv|\.mat)/ringring_$tag\1/g" "s/figure_ring_coupling_/figure_ringring_${tag}_/"; }
rr torres_h750 's/^(A.height = )740e-9/\1750e-9/' 's/^(B.height = )740e-9/\1750e-9/'
rr zhuDev2_h750 's/^(A.R      = )227.26e-6/\1255.9e-6/' 's/^(A.width  = )1800e-9/\11500e-9/' 's/^(A.height = )740e-9/\1750e-9/' \
 's/^(B.R      = )23.36e-6/\1233.0e-6/' 's/^(B.height = )740e-9/\1750e-9/' 's/^(lambda0       = )1565e-9/\11550e-9/' 's/^(gaps = )\(0.3:0.05:0.6\)/\1(0.3:0.1:1.0)/'
rr zhuDev3_h750 's/^(A.R      = )227.26e-6/\1255.9e-6/' 's/^(A.height = )740e-9/\1750e-9/' \
 's/^(B.R      = )23.36e-6/\1233.0e-6/' 's/^(B.width  = )1800e-9/\13400e-9/' 's/^(B.height = )740e-9/\1750e-9/' 's/^(lambda0       = )1565e-9/\11550e-9/' 's/^(gaps = )\(0.3:0.05:0.6\)/\1(0.3:0.1:1.0)/'
sed -i 's/\r$//' dint_h750.m
