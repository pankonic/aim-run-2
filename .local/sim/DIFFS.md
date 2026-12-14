# DIFFS: local copies versus owner originals

Generated with `diff --strip-trailing-cr original copy` (lines starting < are original, > are copy). Every copy also gets the same 2-line header (addpath to the owner's solver folder, cd into `results/`). Copies made by `make_copies.sh`.

## dint_h750.m  (original: test_dispersion_Dint.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
<     'Torres_main_1p8',    227.26e-6,  1800e-9,   740e-9,   1565e-9
<     'Torres_aux_1p8',      23.36e-6,  1800e-9,   740e-9,   1565e-9
<     'Zhu_NR_1p8',         233.0e-6,   1800e-9,   786e-9,   1550e-9
<     'Zhu_NR_2p5',         233.0e-6,   2500e-9,   786e-9,   1550e-9
<     'Zhu_NR_3p4',         233.0e-6,   3400e-9,   786e-9,   1550e-9
<     'Zhu_RC_1p5',         255.9e-6,   1500e-9,   786e-9,   1550e-9
>     'Torres_main_1p8_h750',    227.26e-6,  1800e-9,   750e-9,   1565e-9
>     'Torres_aux_1p8_h750',      23.36e-6,  1800e-9,   750e-9,   1565e-9
>     'Zhu_NR_1p8_h750',         233.0e-6,   1800e-9,   750e-9,   1550e-9
>     'Zhu_NR_2p5_h750',         233.0e-6,   2500e-9,   750e-9,   1550e-9
>     'Zhu_NR_3p4_h750',         233.0e-6,   3400e-9,   750e-9,   1550e-9
>     'Zhu_RC_1p5_h750',         255.9e-6,   1500e-9,   750e-9,   1550e-9
>     'Zhu_RC_1p8_h750',       255.9e-6,   1800e-9,   750e-9,   1550e-9
```

## ringbus_torres_main_h750.m  (original: test_ring_bus_coupling_vs_gap.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< ring.height = 740e-9;
> ring.height = 750e-9;
< gaps = (0.2:0.1:0.8)*1e-6;    % edge-to-edge gaps [m]
> gaps = (0.2:0.1:1.0)*1e-6;    % edge-to-edge gaps [m]
< writetable(T, 'ring_bus_coupling_vs_gap.csv');
> writetable(T, 'ringbus_torres_main_h750.csv');
< print -dpng figure_ring_bus_Qe
> print -dpng figure_ringbus_torres_main_h750
```

## ringbus_torres_aux_h750.m  (original: test_ring_bus_coupling_vs_gap.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< ring.R      = 227.26e-6;      % ring centre radius
> ring.R      = 23.36e-6;      % ring centre radius
< ring.height = 740e-9;
> ring.height = 750e-9;
< gaps = (0.2:0.1:0.8)*1e-6;    % edge-to-edge gaps [m]
< Qi   = 14e6;                  % intrinsic Q of the ring (only for loaded-Q column)
> gaps = (0.4:0.1:1.0)*1e-6;    % edge-to-edge gaps [m]
> Qi   = 0.6e6;                  % intrinsic Q of the ring (only for loaded-Q column)
< writetable(T, 'ring_bus_coupling_vs_gap.csv');
> writetable(T, 'ringbus_torres_aux_h750.csv');
< print -dpng figure_ring_bus_Qe
> print -dpng figure_ringbus_torres_aux_h750
```

## ringbus_torres_bus2_h750.m  (original: test_ring_bus_coupling_vs_gap.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< ring.height = 740e-9;
> ring.height = 750e-9;
< gaps = (0.2:0.1:0.8)*1e-6;    % edge-to-edge gaps [m]
> gaps = (0.6:0.1:1.4)*1e-6;    % edge-to-edge gaps [m]
< writetable(T, 'ring_bus_coupling_vs_gap.csv');
> writetable(T, 'ringbus_torres_bus2_h750.csv');
< print -dpng figure_ring_bus_Qe
> print -dpng figure_ringbus_torres_bus2_h750
```

## pulley_zhuNR_1p8_h750.m  (original: test_pulley_coupling_vs_gap.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< ring.R = 255.9e-6;  ring.width = 1500e-9;  ring.height = 786e-9;
> ring.R = 233.0e-6;  ring.width = 1800e-9;  ring.height = 750e-9;
< Qi         = 6.75e6;                  % ring intrinsic Q
< Qe_target  = 0.38e6;                  % desired external Q
> Qi         = 6.48e6;                  % ring intrinsic Q
> Qe_target  = 3.81e6;                  % desired external Q
< save('pulley_coupling.mat', 'bus_widths','gaps','theta_deg','Kmap','dnu','kloc','dgv', ...
> save('pulley_zhuNR_1p8_h750.mat', 'bus_widths','gaps','theta_deg','Kmap','dnu','kloc','dgv', ...
< print -dpng figure_pulley_coupling
> print -dpng figure_pulley_zhuNR_1p8_h750
```

## pulley_zhuNR_3p4_h750.m  (original: test_pulley_coupling_vs_gap.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< ring.R = 255.9e-6;  ring.width = 1500e-9;  ring.height = 786e-9;
> ring.R = 233.0e-6;  ring.width = 3400e-9;  ring.height = 750e-9;
< bus_widths = (0.8:0.1:1.4)*1e-6;      % pulley bus widths to scan
> bus_widths = (1.4:0.2:2.6)*1e-6;      % pulley bus widths to scan
< Qi         = 6.75e6;                  % ring intrinsic Q
< Qe_target  = 0.38e6;                  % desired external Q
> Qi         = 20.64e6;                  % ring intrinsic Q
> Qe_target  = 3.29e6;                  % desired external Q
< save('pulley_coupling.mat', 'bus_widths','gaps','theta_deg','Kmap','dnu','kloc','dgv', ...
> save('pulley_zhuNR_3p4_h750.mat', 'bus_widths','gaps','theta_deg','Kmap','dnu','kloc','dgv', ...
< print -dpng figure_pulley_coupling
> print -dpng figure_pulley_zhuNR_3p4_h750
```

## pulley_zhuRC_1p5_h750.m  (original: test_pulley_coupling_vs_gap.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< ring.R = 255.9e-6;  ring.width = 1500e-9;  ring.height = 786e-9;
> ring.R = 255.9e-6;  ring.width = 1500e-9;  ring.height = 750e-9;
< save('pulley_coupling.mat', 'bus_widths','gaps','theta_deg','Kmap','dnu','kloc','dgv', ...
> save('pulley_zhuRC_1p5_h750.mat', 'bus_widths','gaps','theta_deg','Kmap','dnu','kloc','dgv', ...
< print -dpng figure_pulley_coupling
> print -dpng figure_pulley_zhuRC_1p5_h750
```

## pulley_zhuRC_1p8_h750.m  (original: test_pulley_coupling_vs_gap.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< ring.R = 255.9e-6;  ring.width = 1500e-9;  ring.height = 786e-9;
> ring.R = 255.9e-6;  ring.width = 1800e-9;  ring.height = 750e-9;
< bus_widths = (0.8:0.1:1.4)*1e-6;      % pulley bus widths to scan
> bus_widths = (0.9:0.1:1.5)*1e-6;      % pulley bus widths to scan
< Qi         = 6.75e6;                  % ring intrinsic Q
< Qe_target  = 0.38e6;                  % desired external Q
> Qi         = 6.67e6;                  % ring intrinsic Q
> Qe_target  = 0.25e6;                  % desired external Q
< save('pulley_coupling.mat', 'bus_widths','gaps','theta_deg','Kmap','dnu','kloc','dgv', ...
> save('pulley_zhuRC_1p8_h750.mat', 'bus_widths','gaps','theta_deg','Kmap','dnu','kloc','dgv', ...
< print -dpng figure_pulley_coupling
> print -dpng figure_pulley_zhuRC_1p8_h750
```

## ringring_torres_h750.m  (original: test_ring_ring_coupling_vs_gap_TORRES.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< A.height = 740e-9;
> A.height = 750e-9;
< B.height = 740e-9;
> B.height = 750e-9;
< writetable(T, 'ring_ring_coupling_vs_gap.csv');
< save('ring_ring_coupling_vs_gap.mat', 'gaps','kAB','kBA','kmag','kc','Kpow','J','split', ...
> writetable(T, 'ringring_torres_h750.csv');
> save('ringring_torres_h750.mat', 'gaps','kAB','kBA','kmag','kc','Kpow','J','split', ...
< print -dpng figure_ring_coupling_1
> print -dpng figure_ringring_torres_h750_1
<     print -dpng figure_ring_coupling_2
>     print -dpng figure_ringring_torres_h750_2
```

## ringring_zhuDev2_h750.m  (original: test_ring_ring_coupling_vs_gap_TORRES.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< lambda0       = 1565e-9;
> lambda0       = 1550e-9;
< A.R      = 227.26e-6;
< A.width  = 1800e-9;
< A.height = 740e-9;
> A.R      = 255.9e-6;
> A.width  = 1500e-9;
> A.height = 750e-9;
< B.R      = 23.36e-6;
> B.R      = 233.0e-6;
< B.height = 740e-9;
> B.height = 750e-9;
< gaps = (0.3:0.05:0.6)*1e-6;          % edge-to-edge gaps [m]
> gaps = (0.3:0.1:1.0)*1e-6;          % edge-to-edge gaps [m]
< writetable(T, 'ring_ring_coupling_vs_gap.csv');
< save('ring_ring_coupling_vs_gap.mat', 'gaps','kAB','kBA','kmag','kc','Kpow','J','split', ...
> writetable(T, 'ringring_zhuDev2_h750.csv');
> save('ringring_zhuDev2_h750.mat', 'gaps','kAB','kBA','kmag','kc','Kpow','J','split', ...
< print -dpng figure_ring_coupling_1
> print -dpng figure_ringring_zhuDev2_h750_1
<     print -dpng figure_ring_coupling_2
>     print -dpng figure_ringring_zhuDev2_h750_2
```

## ringring_zhuDev3_h750.m  (original: test_ring_ring_coupling_vs_gap_TORRES.m)
```diff
> %% [LOCAL COPY] added: solver path + results folder
> addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
< lambda0       = 1565e-9;
> lambda0       = 1550e-9;
< A.R      = 227.26e-6;
> A.R      = 255.9e-6;
< A.height = 740e-9;
> A.height = 750e-9;
< B.R      = 23.36e-6;
< B.width  = 1800e-9;
< B.height = 740e-9;
> B.R      = 233.0e-6;
> B.width  = 3400e-9;
> B.height = 750e-9;
< gaps = (0.3:0.05:0.6)*1e-6;          % edge-to-edge gaps [m]
> gaps = (0.3:0.1:1.0)*1e-6;          % edge-to-edge gaps [m]
< writetable(T, 'ring_ring_coupling_vs_gap.csv');
< save('ring_ring_coupling_vs_gap.mat', 'gaps','kAB','kBA','kmag','kc','Kpow','J','split', ...
> writetable(T, 'ringring_zhuDev3_h750.csv');
> save('ringring_zhuDev3_h750.mat', 'gaps','kAB','kBA','kmag','kc','Kpow','J','split', ...
< print -dpng figure_ring_coupling_1
> print -dpng figure_ringring_zhuDev3_h750_1
<     print -dpng figure_ring_coupling_2
>     print -dpng figure_ringring_zhuDev3_h750_2
```
