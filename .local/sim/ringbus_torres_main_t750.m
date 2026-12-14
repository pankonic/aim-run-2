%% test_ring_bus_coupling_vs_gap.m
%  Ring <-> bus-waveguide coupling versus gap, using the same 3-D overlap
%  machinery as test_ring_ring_coupling_vs_gap_TORRES.m.
%
%  The straight bus is modelled as a ring of very large radius (R_bus = 20 mm,
%  curvature error on the coupling ~1%). Output: power coupling K per pass and
%  the external (coupling) quality factor of the ring,
%       kappa_ex = K * FSR_ring        [1/s, energy decay rate]
%       Q_e      = omega0 / kappa_ex
%
%  Default parameters reproduce Torres-Company Device 1 (Nat. Photon. 17, 992):
%    main ring R = 227.26 um, 1800 x 740 nm, bus 1800 nm wide
%    measured: gap 300 nm -> Q_e ~ 1-2 M (main ring)
%    aux ring R = 23.36 um,  gap 670 nm -> Q_e ~ 50 M (drop)
%
%  Needs the Coupled_Rings_Overlap package on the path (incl. solve_ring_fast.m).

clear; close all;
%% [LOCAL COPY] added: solver path + results folder
addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
c0 = 299792458;

%% ── User parameters ────────────────────────────────────────────────────
lambda0       = 1565e-9;
material_ring = 'si3n4';
material_clad = 'sio2';

ring.R      = 225.692e-6;      % ring centre radius
ring.width  = 1800e-9;
ring.height = 750e-9;

bus.R       = 20e-3;          % "straight" bus = huge ring
bus.width   = 1800e-9;        % bus width (phase matching depends on this!)
bus.height  = ring.height;

gaps = (0.2:0.1:1.0)*1e-6;    % edge-to-edge gaps [m]
Qi   = 14e6;                  % intrinsic Q of the ring (only for loaded-Q column)
Qe_target = [];               % e.g. 1.5e6 -> prints the gap that gives it

ratioo  = 0.6;
Nr_ring = round(80*ratioo);   Nz_ring = round(60*ratioo);
Nr_clad0 = round(160*ratioo); Nz_clad = round(120*ratioo);
pad_extra = 2.0e-6;

ov.extra_gap = 6e-6;  ov.dy = 0.2e-6;  ov.chunk = 40;
fix_boundary = true;
dlam_ng = 1e-9;

%% ── Mode solutions ─────────────────────────────────────────────────────
G = {ring, bus};  names = {'ring','bus'};  sols = cell(1,2);
for ir = 1:2
    Gi = G{ir};  Gp = G{3-ir};
    pad_rho = max(2*Gi.width, max(gaps) + Gp.width + pad_extra);
    pad_z   = 2*Gi.height;
    Nr_clad = round(Nr_clad0 * (Gi.width + 2*pad_rho)/(5*Gi.width));
    fprintf('Solving %s: R = %.3g um, w = %.0f nm\n', names{ir}, Gi.R*1e6, Gi.width*1e9);
    sols{ir} = solve_ring_fast(lambda0, material_ring, material_clad, Gi, ...
        Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z);
end
% ring group index -> FSR
Gi = ring; pad_rho = max(2*Gi.width, max(gaps) + bus.width + pad_extra);
Nr_clad = round(Nr_clad0 * (Gi.width + 2*pad_rho)/(5*Gi.width));
sm = solve_ring_fast(lambda0-dlam_ng, material_ring, material_clad, Gi, Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, 2*Gi.height);
sp = solve_ring_fast(lambda0+dlam_ng, material_ring, material_clad, Gi, Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, 2*Gi.height);
ng_ring = sols{1}.n_eff(1) - lambda0*(sp.n_eff(1) - sm.n_eff(1))/(2*dlam_ng);
FSR = c0/(ng_ring*2*pi*ring.R);

SR = prepare_mode(sols{1}, 1, ring, lambda0, fix_boundary);
SB = prepare_mode(sols{2}, 1, bus,  lambda0, fix_boundary);
fprintf('ring: n_eff = %.5f, n_g = %.4f, FSR = %.3f GHz\n', SR.n_eff, ng_ring, FSR/1e9);
fprintf('bus : n_eff = %.5f   (phase mismatch dn = %.4f)\n', SB.n_eff, SB.n_eff - SR.n_eff);

%% ── Overlap vs gap ─────────────────────────────────────────────────────
Ng = numel(gaps);  kRB = complex(zeros(Ng,1));  kBR = kRB;
for ig = 1:Ng
    g = gaps(ig);
    D = ring.R + ring.width/2 + g + bus.R + bus.width/2;
    [I1, o1] = ring_ring_overlap(SR, SB, D, ov);  kBR(ig) = conj(I1);
    [I2, o2] = ring_ring_overlap(SB, SR, D, ov);  kRB(ig) = conj(I2);
    if o1.frac_outside_c > 0 || o2.frac_outside_c > 0
        warning('gap %.2f um: partner core outside FEM domain -> increase pad_rho', g*1e6);
    end
    fprintf('gap = %4.2f um : |k_RB| = %.4e  |k_BR| = %.4e\n', g*1e6, abs(kRB(ig)), abs(kBR(ig)));
end

kmag = sqrt(abs(kRB.*kBR));
K    = sin(kmag).^2;
w0   = 2*pi*c0/lambda0;
kex  = K*FSR;                     % [1/s]
Qe   = w0./kex;
QL   = 1./(1./Qe + 1/Qi);
T = table(gaps(:)*1e6, kmag, K*100, Qe/1e6, QL/1e6, kex/(2*pi)/1e6, Qe/Qi, ...
    'VariableNames', {'gap_um','kappa','K_percent','Qe_M','QL_M','kex_2pi_MHz','Qe_over_Qi'});
disp(T);
writetable(T, 'ringbus_torres_main_h750.csv');

pf = polyfit(gaps(:)*1e6, log(Qe), 1);
if ~isempty(Qe_target)
    for q = Qe_target(:).'
        fprintf('Q_e = %.3g  ->  gap ~ %.0f nm (exp. fit)\n', q, (log(q)-pf(2))/pf(1)*1e3);
    end
end

figure; semilogy(gaps*1e6, Qe, 'o-', gaps*1e6, Qi*ones(size(gaps)), '--'); grid on;
xlabel('gap [\mum]'); ylabel('Q_e'); legend('Q_e (overlap)', 'Q_i'); title('ring-bus external Q');
print -dpng figure_ringbus_torres_main_h750

%% ======================================================================
function Sm = prepare_mode(sol, md, G, lambda0, fix_boundary)
E = sol.E{md};  H = sol.H{md};
geom = struct('R',G.R,'width',G.width,'height',G.height,'lambda0',lambda0);
Sm = ring_mode_prepare(sol.rho_all, sol.z_all, sol.elements, sol.eps_elem, ...
    E(:,1), E(:,2), E(:,3), H(:,1), H(:,2), H(:,3), sol.n_eff(md), geom, ...
    struct('fix_boundary', fix_boundary));
end
