%% ring_ring_coupling_vs_gap.m
%  Coupling coefficient between two side-coupled ring resonators versus gap,
%  from the 3-D mode-overlap (coupled-mode) integral of FEM ring modes.
%
%  Needs on the MATLAB path:
%    FEM_Ring_Solver_fields_interp.m   (your function, saved as its own file)
%    FEM_Ring_Solver_fields.m, generate_mesh.m, build_edges.m, get_refractive_index.m, ...
%    ring_mode_prepare.m, ring_mode_eval.m, ring_ring_overlap.m   (this package)
%
%  Theory (see ring_ring_overlap.m for details)
%    kappa_AB = (omega*eps0/4) (eps_core-eps_clad) \int_{core A} E_A^* . E_B dV
%    E_A, E_B : 3-D ring fields  [E_rho, E_phi, E_z](rho,z) * exp(j*nu*phi),
%               each normalised to 1 W, ring B mirrored about the gap mid-plane.
%    The volume integral runs over the whole curved coupling region, so the
%    gap growth and the phase mismatch along the coupler are included.
%    One coupler:   field (amplitude) coupling  kc = sin|kappa|,  power  K = kc^2
%    Coupled rings: coupling rate  J = kc*FSR  [rad/s],  splitting  2J/(2*pi) = kc*FSR/pi [Hz]

clear; close all;
%% [LOCAL COPY] added: solver path + results folder
addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); addpath(fullfile(fileparts(mfilename('fullpath')),'solver_mod')); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
c0 = 299792458;

%% ── User parameters ────────────────────────────────────────────────────
lambda0       = 1550e-9;
material_ring = 'si3n4';
material_clad = 'sio2';

% ring A
A.R      = 250.812e-6;
A.width  = 1800e-9;
A.height = 750e-9;
% ring B  (set equal to A for identical rings)
B.R      = 227.936e-6;
B.width  = 3400e-9;
B.height = 750e-9;

same_rings = isequal(A, B);

modeA = 1;        % 1 = first (TE) mode, 2 = second mode of ring A
modeB = 1;        % mode of ring B to couple to

gaps = (0.3:0.1:1.0)*1e-6;          % edge-to-edge gaps [m]

% FEM mesh (same densities as your example). The cladding seed count is
% scaled with the domain width so the cladding resolution stays the same.
ratioo  = 0.6;
Nr_ring = round(80*ratioo);   Nz_ring = round(60*ratioo);
Nr_clad0 = round(160*ratioo); Nz_clad = round(120*ratioo);
pad_extra = 2.0e-6;           % margin beyond (gap_max + partner width)
mode_plot = 0;

% overlap integration
ov.extra_gap = 6e-6;          % integrate until the gap has opened by 6 um
ov.dy        = 0.2e-6;        % arc-length step on ring A (0.1e-6 to check convergence)
ov.chunk     = 40;

% options
fix_boundary = true;          % one-sided normal E at core walls (see ring_mode_prepare)
compute_ng   = true;          % group index (2 extra solves per ring) -> FSR, J, splitting
dlam_ng      = 1e-9;          % +/- wavelength step for n_g

%% ── Mode solutions ─────────────────────────────────────────────────────
rings = {A, B};
if same_rings, nsolve = 1; else, nsolve = 2; end
sols = cell(1,2);  ngs = cell(1,2);
for ir = 1:nsolve
    G  = rings{ir};
    Gp = rings{3-ir};                                % partner ring
    pad_rho = max(2*G.width, max(gaps) + Gp.width + pad_extra);
    pad_z   = 2*G.height;
    % keep the cladding seed spacing of the original example (domain 5*width wide)
    Nr_clad = round(Nr_clad0 * (G.width + 2*pad_rho)/(5*G.width));

    fprintf('Ring %d: R = %.2f um, w = %.0f nm, h = %.0f nm, pad_rho = %.2f um\n', ...
        ir, G.R*1e6, G.width*1e9, G.height*1e9, pad_rho*1e6);
    sols{ir} = solve_ring(lambda0, material_ring, material_clad, G, ...
        Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z, mode_plot);

    ngs{ir} = [NaN NaN];
    if compute_ng     % n_g = n_eff - lambda dn_eff/dlambda, both modes
        sm = solve_ring(lambda0-dlam_ng, material_ring, material_clad, G, ...
            Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z, 0);
        sp = solve_ring(lambda0+dlam_ng, material_ring, material_clad, G, ...
            Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z, 0);
        ngs{ir} = sols{ir}.n_eff - lambda0*(sp.n_eff - sm.n_eff)/(2*dlam_ng);
    end
end
if same_rings, sols{2} = sols{1}; ngs{2} = ngs{1}; end

geomA = struct('R',A.R,'width',A.width,'height',A.height,'lambda0',lambda0);
geomB = struct('R',B.R,'width',B.width,'height',B.height,'lambda0',lambda0);
SA = prepare_mode(sols{1}, modeA, geomA, fix_boundary);
SB = prepare_mode(sols{2}, modeB, geomB, fix_boundary);
ng = [ngs{1}(modeA), ngs{2}(modeB)];
fprintf('Ring A mode %d: n_eff = %.6f, nu = %.3f, n_g = %.5f, raw P = %.3e W\n', ...
    modeA, SA.n_eff, SA.nu, ng(1), SA.P_raw);
fprintf('Ring B mode %d: n_eff = %.6f, nu = %.3f, n_g = %.5f, raw P = %.3e W\n', ...
    modeB, SB.n_eff, SB.nu, ng(2), SB.P_raw);

%% ── Overlap vs gap ─────────────────────────────────────────────────────
Ng = numel(gaps);
kAB = complex(zeros(Ng,1));  kBA = kAB;
prof = cell(Ng,1);
for ig = 1:Ng
    g = gaps(ig);
    D = A.R + A.width/2 + g + B.R + B.width/2;      % centre-to-centre distance

    tic;
    % kappa_BA (B driven by A): integral over core A ;  kappa_AB: over core B
    [I_A, oA] = ring_ring_overlap(SA, SB, D, ov);   kBA(ig) = conj(I_A);
    if same_rings && modeA == modeB
        kAB(ig) = kBA(ig);  oB = oA;                    % identical by mirror symmetry
    else
        [I_B, oB] = ring_ring_overlap(SB, SA, D, ov);  kAB(ig) = conj(I_B);
    end
    prof{ig} = oA;                                   % local profile, ring-A arc length
    if oA.frac_outside_c > 0 || oB.frac_outside_c > 0
        warning('gap %.2f um: part of the partner core lies outside the FEM domain -> increase pad_rho', g*1e6);
    end
    fprintf('gap = %5.2f um : |k_AB| = %.4e, |k_BA| = %.4e, arg = %+7.2f deg  (%.1f s)\n', ...
        g*1e6, abs(kAB(ig)), abs(kBA(ig)), angle(kAB(ig))*180/pi, toc);
end

%% ── Derived quantities ─────────────────────────────────────────────────
kmag = sqrt(abs(kAB.*kBA));          % symmetrised |kappa| (= |k_AB| for identical rings)
kc   = sin(kmag);                     % field coupling of one coupler
Kpow = kc.^2;                         % power coupling
if all(isfinite(ng))
    FSR_A = c0/(ng(1)*2*pi*A.R);  FSR_B = c0/(ng(2)*2*pi*B.R);   % [Hz]
    J     = kc*sqrt(FSR_A*FSR_B);   % coupling rate [rad/s]  (da/dt = -j J b)
    split = J/pi;                   % supermode splitting [Hz] (= 2J/2pi)
else
    J = nan(Ng,1); split = nan(Ng,1);
end

% exponential fit |kappa| = k0 exp(-gamma*gap)
pf = polyfit(gaps(:)*1e6, log(kmag), 1);
gamma_fit = -pf(1);  k0_fit = exp(pf(2));
fprintf('\nFit: |kappa| = %.4g * exp(-%.4f * gap[um])\n', k0_fit, gamma_fit);

T = table(gaps(:)*1e6, real(kAB), imag(kAB), abs(kAB), abs(kBA), kmag, kc, Kpow, J/(2*pi)/1e9, split/1e9, ...
    'VariableNames', {'gap_um','Re_kAB','Im_kAB','abs_kAB','abs_kBA','kappa','kc_field','K_power','J_over_2pi_GHz','splitting_GHz'});
disp(T);
writetable(T, 'ringring_zhuDev3_h750.csv');
save('ringring_zhuDev3_h750.mat', 'gaps','kAB','kBA','kmag','kc','Kpow','J','split', ...
     'ng','A','B','modeA','modeB','lambda0','ov','fix_boundary','prof','gamma_fit','k0_fit');

%% ── Plots ──────────────────────────────────────────────────────────────
figure('Position',[50 50 1250 420]);
subplot(1,3,1);
semilogy(gaps*1e6, kmag, 'o-'); hold on;
semilogy(gaps*1e6, k0_fit*exp(-gamma_fit*gaps*1e6), '--');
xlabel('gap [\mum]'); 
ylabel('|\kappa|'); grid on;
legend('overlap', sprintf('fit, \\gamma = %.2f \\mum^{-1}', gamma_fit), 'Location','southwest');
title('total field coupling');

subplot(1,3,2);
plot(gaps*1e6, Kpow, 's-'); xlabel('gap [\mum]'); ylabel('K = sin^2|\kappa|');
grid on; legend('power coupling per pass');

subplot(1,3,3);
o = prof{1};
plot(o.s*1e6, abs(o.dkappa_ds)*1e-3, '-', o.s*1e6, real(o.dkappa_ds)*1e-3, '--');
xlabel('arc length s [\mum]'); ylabel('d\kappa/ds [mm^{-1}]'); grid on;
legend('|.|','Re'); title(sprintf('local coupling, gap = %.2f \\mum', gaps(1)*1e6));
print -dpng figure_ringring_zhuDev3_h750_1

if all(isfinite(split))
    figure; plot(gaps*1e6, split/1e9, 'o-'); grid on;
    xlabel('gap [\mum]'); ylabel('supermode splitting [GHz]');
    title('coupled-ring splitting  \kappa_c FSR/\pi');
    print -dpng figure_ringring_zhuDev3_h750_2
end

%% ======================================================================
function sol = solve_ring(lambda0, material_ring, material_clad, G, ...
    Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z, mode_plot)
% Wrapper around your FEM_Ring_Solver_fields_interp (18 outputs).
[n1, n2, Er1, Ep1, Ez1, Hr1, Hp1, Hz1, Er2, Ep2, Ez2, Hr2, Hp2, Hz2, ...
    rho_all, z_all, elements, eps_elem] = FEM_Ring_Solver_fields_interp( ...
    lambda0, material_ring, material_clad, G.R, G.width, G.height, ...
    Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z, mode_plot);
sol.n_eff = [n1 n2];
sol.E = {[Er1 Ep1 Ez1], [Er2 Ep2 Ez2]};
sol.H = {[Hr1 Hp1 Hz1], [Hr2 Hp2 Hz2]};
sol.rho_all = rho_all;  sol.z_all = z_all;
sol.elements = elements;  sol.eps_elem = eps_elem;
end

function Sm = prepare_mode(sol, md, geom, fix_boundary)
E = sol.E{md};  H = sol.H{md};
Sm = ring_mode_prepare(sol.rho_all, sol.z_all, sol.elements, sol.eps_elem, ...
    E(:,1), E(:,2), E(:,3), H(:,1), H(:,2), H(:,3), sol.n_eff(md), geom, ...
    struct('fix_boundary', fix_boundary));
end
