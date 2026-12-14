%% test_dispersion_Dint.m
%  Integrated dispersion D_int of a ring, from the same FEM ring solver
%  (FEM_Ring_Solver_fields) used by the coupling scripts.
%
%  For each azimuthal order m = m0 + mu the solver returns the resonance
%  frequency f_mu of the fundamental TE mode. Material dispersion is included:
%  each solve uses the Si3N4/SiO2 indices at that mode's own wavelength
%  (predicted from the modes already solved, then corrected once if needed).
%
%     omega_mu = omega_0 + D1*mu + D2*mu^2/2 + D3*mu^3/6 + ...
%     D_int(mu) = omega_mu - omega_0 - D1*mu
%     beta2     = -n_g * D2 / (c * D1^2)       (D2 > 0  <=>  anomalous, beta2 < 0)
%
%  mu is sampled every mu_step (sparse is fine: the polynomial fit gives D1..D4,
%  and the raw samples give D_int directly). Dispersive waves sit where D_int
%  crosses zero again.
%
%  Output per case: Dint_<name>.csv (mu, lambda_nm, f_THz, Dint_2pi_GHz),
%  a summary table Dint_summary.csv and figure_Dint.png (or *_<name> when one case runs).
%  Large runs in one MATLAB session have crashed (access violation) before: to run
%  one case per session,  matlab -batch "run_cases = 3; test_dispersion_Dint"
%
%  Mode family: the solver returns the modes nearest the shift for a given m, so the
%  search for m0 starts above every guided family (see below) to land on TE0. Check
%  n_eff0 in the summary: TE0 has the largest n_eff of all modes.
%  Needs the Coupled_Rings_Overlap package on the path.

clearvars -except run_cases; close all;   % run_cases may be set before calling
%% [LOCAL COPY] added: solver path + results folder
addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
c0 = 299792458;

%% ── Cases (edit / comment out as needed) ───────────────────────────────
%          name             R [m]       width [m]  height [m]  pump [m]
cases = {
    'W_Tmain_1p2', 227.26e-6, 1200e-9, 750e-9, 1565e-9
    'W_Tmain_1p3', 227.26e-6, 1300e-9, 750e-9, 1565e-9
    'W_Tmain_1p4', 227.26e-6, 1400e-9, 750e-9, 1565e-9
    'W_Tmain_1p5', 227.26e-6, 1500e-9, 750e-9, 1565e-9
    'W_Tmain_1p6', 227.26e-6, 1600e-9, 750e-9, 1565e-9
    'W_Tmain_1p8', 227.26e-6, 1800e-9, 750e-9, 1565e-9
    'W_Taux_1p2', 23.36e-6, 1200e-9, 750e-9, 1565e-9
    'W_Taux_1p3', 23.36e-6, 1300e-9, 750e-9, 1565e-9
    'W_Taux_1p4', 23.36e-6, 1400e-9, 750e-9, 1565e-9
    'W_Taux_1p5', 23.36e-6, 1500e-9, 750e-9, 1565e-9
    'W_Taux_1p6', 23.36e-6, 1600e-9, 750e-9, 1565e-9
    'W_Taux_1p8', 23.36e-6, 1800e-9, 750e-9, 1565e-9
    'W_ZhuNR_1p4', 225.726e-6, 1400e-9, 750e-9, 1550e-9
    'W_ZhuRC_1p4', 247.664e-6, 1400e-9, 750e-9, 1550e-9
    'CAL_R237_1p4', 237.0e-6, 1400e-9, 750e-9, 1550e-9
    };
if ~exist('run_cases','var'), run_cases = 1:size(cases,1); end   % e.g. run_cases = [1 3]

material_ring = 'si3n4';
material_clad = 'sio2';
mu_max  = 150;                    % +- mode range (about +-90 nm for 100 GHz FSR)
mu_step = 10;                     % sampling step in mu
mu_max_small = 15;                % range used for the small (~1 THz FSR) ring
fit_order = 5;                    % polynomial order for omega(mu)
lam_tol = 1e-12;                  % re-solve if guessed and solved lambda differ by > 1 pm

ratioo  = 0.6;
Nr_ring = round(80*ratioo);  Nz_ring = round(60*ratioo);
Nr_clad0 = round(160*ratioo); Nz_clad = round(120*ratioo);

%% ── Run ────────────────────────────────────────────────────────────────
summ = {};
figure('Position',[100 100 1100 450]);
for ic = run_cases
    [name, R, w, h, lam0] = cases{ic,:};
    G = struct('R',R,'width',w,'height',h);
    if R < 50e-6, mmax = mu_max_small; step = 1; else, mmax = mu_max; step = mu_step; end
    fprintf('\n===== %s : R = %.2f um, %g x %g nm, pump %.1f nm =====\n', name, R*1e6, w*1e9, h*1e9, lam0*1e9);

    % mesh (fixed); permittivities are re-set per wavelength
    pad_rho = 2*w + 1e-6;  pad_z = 2*h;
    Nr_clad = round(Nr_clad0*(w + 2*pad_rho)/(5*w));
    nr0 = get_refractive_index(material_ring, lam0*1e6);
    nc0 = get_refractive_index(material_clad, lam0*1e6);
    ri = R - w/2;  ro = R + w/2;
    [rho_all, z_all, el, eps0] = generate_mesh(ri, ro, h, ri-pad_rho, ro+pad_rho, ...
        -h/2-pad_z, h/2+pad_z, nr0, nc0, Nr_ring, Nz_ring, Nr_clad, Nz_clad);
    core = abs(eps0 - nr0^2) < 1e-9;
    [edges, elemEdges, edgeSigns] = build_edges(el);

    % f = solve(m, lambda_guess) -> TE resonance frequency [Hz] and n_eff
    solve = @(m, lam) solve_one(m, lam, material_ring, material_clad, G, rho_all, z_all, el, ...
        core, edges, elemEdges, edgeSigns, Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z);

    % ---- pump order m0: resonance closest to lam0, on the FUNDAMENTAL TE family.
    % The solver returns the modes nearest sigma = k0^2 for the given m, so the family
    % it lands on depends on the starting m. Starting from m = n_core*k0*R puts every
    % guided family below lam0, and the highest-index one (TE0) is then the nearest.
    % (A starting m that is too small lands on TE1/TE2 instead: wrong FSR and D2.)
    k0 = 2*pi/lam0;
    m0 = round(nr0*k0*R);
    [f, ne] = solve(m0, lam0);
    for it = 1:8
        m_new = round(ne*k0*R);
        if m_new == m0, break; end
        m0 = m_new;  [f, ne] = solve(m0, lam0);
    end
    if abs(c0/f - lam0) > 0.6*lam0^2/(2*pi*R*2.1)   % more than ~half an FSR away
        warning('%s: m0 iteration did not converge onto lam0', name);
    end
    [f, ne] = solve(m0, c0/f);                       % self-consistent material index
    fprintf('m0 = %d : lambda = %.3f nm, n_eff = %.5f\n', m0, c0/f*1e9, ne);

    % ---- sweep mu outward from 0 on both sides
    mus = unique([0:step:mmax, -(0:step:mmax)]);
    F = nan(size(mus));  F(mus==0) = f;
    for side = [1 -1]
        for mu = side*(step:step:mmax)
            done = ~isnan(F);
            md = mus(done);  fd = F(done);
            % predict f_mu from the solved points nearest to this side
            [~, ord] = sort(abs(md - mu));  use = ord(1:min(3,numel(ord)));
            if numel(use) == 1
                ng_est = 2.1;  f_pred = fd(use) + mu*c0/(2*pi*R*ng_est);
            else
                p = polyfit(md(use), fd(use), numel(use)-1);  f_pred = polyval(p, mu);
            end
            [fm, ~] = solve(m0+mu, c0/f_pred);
            if abs(c0/fm - c0/f_pred) > lam_tol
                [fm, ~] = solve(m0+mu, c0/fm);
            end
            F(mus==mu) = fm;
            fprintf('  mu = %+4d : lambda = %.3f nm\n', mu, c0/fm*1e9);
        end
    end

    % ---- fit and D_int
    om = 2*pi*F;
    nfit = min(fit_order, numel(mus)-1);
    p = polyfit(mus, om - om(mus==0), nfit);      % omega_mu - omega_0
    dp = p;  D = zeros(1,4);
    for k = 1:4                                    % D_k = k-th derivative at mu = 0
        dp = polyder(dp);  if isempty(dp), break; end
        D(k) = polyval(dp, 0);
    end
    D1 = D(1);  D2 = D(2);
    Dint = om - om(mus==0) - D1*mus;               % [rad/s]
    ng   = c0/(R*D1);
    beta2 = -ng*D2/(c0*D1^2);                      % [s^2/m]

    % dispersive-wave estimate: zero crossings of the fitted D_int (excluding mu = 0)
    mu_f = linspace(-mmax, mmax, 4001);
    Dint_f = polyval(p, mu_f) - D1*mu_f;
    zc = mu_f(find(diff(sign(Dint_f)) ~= 0 & abs(mu_f(1:end-1)) > 3));
    if isempty(zc), dw = 'none in range';
    else, dw = strjoin(arrayfun(@(x) sprintf('%.0f nm', c0/(F(mus==0)+D1*x/2/pi)*1e9), zc, 'uni', 0), ', ');
    end

    fprintf('%s: FSR = D1/2pi = %.3f GHz, n_g = %.4f, D2/2pi = %.1f kHz, D3/2pi = %.2f kHz, beta2 = %.1f ps^2/km\n', ...
        name, D1/2/pi/1e9, ng, D2/2/pi/1e3, D(3)/2/pi/1e3, beta2*1e27);
    fprintf('   GVD is %s; D_int zero crossings (dispersive waves): %s\n', ...
        ternary(D2 > 0, 'ANOMALOUS (soliton OK)', 'NORMAL'), dw);

    T = table(mus(:), c0./F(:)*1e9, F(:)/1e12, Dint(:)/2/pi/1e9, ...
        'VariableNames', {'mu','lambda_nm','f_THz','Dint_2pi_GHz'});
    writetable(T, sprintf('Dint_%s.csv', name));
    summ(end+1,:) = {name, R*1e6, w*1e9, h*1e9, m0, ne, c0/F(mus==0)*1e9, D1/2/pi/1e9, ng, ...
        D2/2/pi/1e3, D(3)/2/pi/1e3, beta2*1e27, string(dw)}; %#ok<SAGROW>

    subplot(1,2,1); hold on;
    plot(mus, Dint/2/pi/1e9, 'o', 'DisplayName', strrep(name,'_',' '));
    subplot(1,2,2); hold on;
    plot(c0./F*1e9, Dint/2/pi/1e9, '-', 'DisplayName', strrep(name,'_',' '));
end

S = cell2table(summ, 'VariableNames', {'name','R_um','width_nm','height_nm','m0','n_eff0','lambda0_nm', ...
    'FSR_GHz','n_g','D2_2pi_kHz','D3_2pi_kHz','beta2_ps2_per_km','dispersive_waves'});
disp(S);
if numel(run_cases) == 1, writetable(S, sprintf('Dint_summary_%s.csv', cases{run_cases,1}));
else, writetable(S, 'Dint_summary.csv'); end

subplot(1,2,1); grid on; xlabel('\mu'); ylabel('D_{int}/2\pi [GHz]'); legend('Location','best'); title('integrated dispersion');
subplot(1,2,2); grid on; xlabel('\lambda [nm]'); ylabel('D_{int}/2\pi [GHz]'); legend('Location','best');
if numel(run_cases) == 1, print('-dpng', ['figure_Dint_' cases{run_cases,1}]); else, print -dpng figure_Dint; end

%% ======================================================================
function [f, ne] = solve_one(m, lam, mat_r, mat_c, G, rho_all, z_all, el, core, ...
    edges, elemEdges, edgeSigns, Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z)
% one FEM solve at azimuthal order m with material indices at wavelength lam [m]
c0 = 299792458;
nr = get_refractive_index(mat_r, lam*1e6);
nc = get_refractive_index(mat_c, lam*1e6);
eps_elem = nc^2*ones(size(core));  eps_elem(core) = nr^2;
evalc(['F = FEM_Ring_Solver_fields(lam, mat_r, mat_c, G.R, G.width, G.height, nr, nc, ' ...
    'rho_all, z_all, el, eps_elem, edges, elemEdges, edgeSigns, ' ...
    'Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z, 0, m);']);
f  = c0/(F.lam_res1*1e-6);
ne = F.n_effs1;
end

function out = ternary(c, a, b)
if c, out = a; else, out = b; end
end
