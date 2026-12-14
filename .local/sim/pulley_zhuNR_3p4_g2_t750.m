%% test_pulley_coupling_vs_gap.m
%  Pulley (concentric-arc) bus coupler for a ring, from the same FEM modes and
%  overlap formalism as the ring-ring / ring-bus scripts.
%
%  Geometry: the bus is an arc concentric with the ring, radius
%       R_b = R + w/2 + gap + w_b/2,
%  wrapped over an angle theta (centred on the coupling point).
%  Because the two guides are concentric, the cross-section overlap is the same
%  at every phi, and the coupling is
%       kappa(theta) = (omega eps0/4) dEps * C * \int_{-theta/2}^{theta/2} exp(j dnu phi) dphi
%                    = (omega eps0/4) dEps * C * 2 sin(dnu theta/2)/dnu
%       C   = \int_core E_ring^* . E_bus  rho drho dz
%       dnu = nu_bus - nu_ring = k0 (n_b R_b - n_r R)   (azimuthal phase mismatch)
%  Phase matching (dnu = 0) needs n_b R_b = n_r R, i.e. a NARROWER bus than the
%  ring, because R_b > R. Wavelength dependence of dnu (group indices) sets the
%  coupling bandwidth:  d(dnu)/domega = (n_g,b R_b - n_g,r R)/c.
%
%  NOT included: the coupling in the transitions where the bus bends away from
%  the arc (adds a little extra coupling, most noticeable for small theta).
%
%  Defaults: Zhu et al. (LSA 2026) resonant coupler (RC): 1500 x 786 nm,
%  R ~ 255.9 um (FSR 87.9 GHz), target Q_e = 0.38 M.
%
%  Needs the Coupled_Rings_Overlap package + solve_ring_fast.m on the path.

clear; close all;
%% [LOCAL COPY] added: solver path + results folder
addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion'); addpath(fullfile(fileparts(mfilename('fullpath')),'solver_mod')); sim_root = fileparts(mfilename('fullpath')); outdir = fullfile(sim_root,'results'); if ~exist(outdir,'dir'), mkdir(outdir); end; cd(outdir);
c0 = 299792458;  eps0 = 8.8541878128e-12;

%% ── User parameters ────────────────────────────────────────────────────
lambda0       = 1550e-9;
material_ring = 'si3n4';
material_clad = 'sio2';

ring.R = 227.936e-6;  ring.width = 3400e-9;  ring.height = 750e-9;

bus_widths = (1.4:0.2:2.6)*1e-6;      % pulley bus widths to scan
gaps       = (0.7:0.1:1.3)*1e-6;      % edge-to-edge gaps (wide-gap rerun)
theta_deg  = 0:0.5:90;                % wrap angles
Qi         = 20.64e6;                  % ring intrinsic Q
Qe_target  = 3.29e6;                  % desired external Q
dlam_span  = 60e-9;                   % +/- span for the coupling spectrum

ratioo  = 0.6;
Nr_ring = round(80*ratioo);   Nz_ring = round(60*ratioo);
Nr_clad0 = round(160*ratioo); Nz_clad = round(120*ratioo);
pad_extra = 2.0e-6;
fix_boundary = true;
dlam_ng = 1e-9;

k0 = 2*pi/lambda0;  w0 = 2*pi*c0/lambda0;

%% ── Ring mode ──────────────────────────────────────────────────────────
pad_rho = max(2*ring.width, max(gaps) + max(bus_widths) + pad_extra);
[SR, ng_r] = mode_with_ng(lambda0, material_ring, material_clad, ring, ...
    Nr_ring, Nz_ring, Nr_clad0, Nz_clad, pad_rho, dlam_ng, fix_boundary);
FSR = c0/(ng_r*2*pi*ring.R);
K_target = w0/(Qe_target*FSR);
fprintf('ring: n_eff = %.5f, n_g = %.4f, FSR = %.3f GHz, K_target = %.3f %%\n', ...
    SR.n_eff, ng_r, FSR/1e9, 100*K_target);

%% ── Bus modes (one solve per width, shifted rigidly in radius per gap) ──
Nb = numel(bus_widths);  SB = cell(1,Nb);  ng_b = zeros(1,Nb);  Rb0 = zeros(1,Nb);
for ib = 1:Nb
    wb = bus_widths(ib);
    Rb0(ib) = ring.R + ring.width/2 + mean(gaps) + wb/2;
    bus = struct('R', Rb0(ib), 'width', wb, 'height', ring.height);
    % domain must contain the ring core for every gap
    pad_b = max(2*wb, (max(gaps)-mean(gaps)) + mean(gaps) + ring.width + pad_extra);
    fprintf('\nbus width %.0f nm\n', wb*1e9);
    [SB{ib}, ng_b(ib)] = mode_with_ng(lambda0, material_ring, material_clad, bus, ...
        Nr_ring, Nz_ring, Nr_clad0, Nz_clad, pad_b, dlam_ng, fix_boundary);
end

%% ── Coupling for every (width, gap, theta) ─────────────────────────────
Ng = numel(gaps);  th = theta_deg*pi/180;
Kmap   = zeros(Nb, Ng, numel(th));
dnu    = zeros(Nb, Ng);  kloc = zeros(Nb, Ng);  dgv = zeros(Nb, Ng);
for ib = 1:Nb
    for ig = 1:Ng
        Rb = ring.R + ring.width/2 + gaps(ig) + bus_widths(ib)/2;
        S  = shift_mode(SB{ib}, Rb, k0);
        [C_rb, C_br] = concentric_overlap(SR, S, Rb0(ib));
        prefR = SR.omega*eps0/4*SR.dEps;   prefB = S.omega*eps0/4*S.dEps;
        a = sqrt(abs(prefR*C_rb) * abs(prefB*C_br));    % |kappa| per radian
        dnu(ib,ig)  = S.nu - SR.nu;
        kloc(ib,ig) = a;
        dgv(ib,ig)  = (ng_b(ib)*Rb - ng_r*ring.R)/c0;     % d(dnu)/domega  [s]
        Kmap(ib,ig,:) = sin(a*abs(arcint(dnu(ib,ig), th))).^2;
    end
end

%% ── Report ─────────────────────────────────────────────────────────────
fprintf('\nAzimuthal phase mismatch dnu = nu_bus - nu_ring  (|dnu|*theta << pi needed)\n');
T1 = array2table(dnu, 'VariableNames', compose('g%dnm', round(gaps*1e9)), ...
    'RowNames', compose('w%dnm', round(bus_widths*1e9)));
disp(T1);

% phase-matched bus width at each gap (linear interpolation of dnu vs width)
wpm = nan(1,Ng);
for ig = 1:Ng
    d = dnu(:,ig);
    k = find(sign(d(1:end-1)) ~= sign(d(2:end)), 1);
    if ~isempty(k)
        wpm(ig) = interp1(d(k:k+1), bus_widths(k:k+1), 0);
    end
end
fprintf('Phase-matched bus width vs gap:\n');
for ig = 1:Ng, fprintf('  gap %3.0f nm : w_b = %.0f nm\n', gaps(ig)*1e9, wpm(ig)*1e9); end

% wrap angle needed for K_target
th_need = nan(Nb, Ng);
for ib = 1:Nb
    for ig = 1:Ng
        k = find(squeeze(Kmap(ib,ig,:)) >= K_target, 1);
        if ~isempty(k), th_need(ib,ig) = theta_deg(k); end
    end
end
fprintf('\nWrap angle [deg] for Q_e = %.3g M (NaN = not reachable)\n', Qe_target/1e6);
T2 = array2table(th_need, 'VariableNames', compose('g%dnm', round(gaps*1e9)), ...
    'RowNames', compose('w%dnm', round(bus_widths*1e9)));
disp(T2);
save('pulley_zhuNR_3p4_g2_t750.mat', 'bus_widths','gaps','theta_deg','Kmap','dnu','kloc','dgv', ...
    'th_need','wpm','K_target','FSR','ng_r','ng_b','ring','Qe_target','Qi','lambda0');

%% ── Coupling spectrum for the best-matched width at each gap ───────────
dlam = linspace(-dlam_span, dlam_span, 1201);
dw   = -w0*dlam/lambda0;                      % omega - omega0
figure('Position',[50 50 1200 420]);
subplot(1,2,1); hold on;
leg = {};
fprintf('\nCoupling bandwidth (first nulls of K around lambda0), best-matched width:\n');
for ig = 1:Ng
    [~, ib] = min(abs(dnu(:,ig)));
    t = th_need(ib,ig);
    if isnan(t), continue; end
    Kl = sin(kloc(ib,ig)*abs(arcint(dnu(ib,ig) + dgv(ib,ig)*dw, t*pi/180))).^2;
    plot((lambda0+dlam)*1e9, Kl*100);
    leg{end+1} = sprintf('g=%.0f nm, w_b=%.0f nm, \\theta=%.1f^o', gaps(ig)*1e9, bus_widths(ib)*1e9, t); %#ok<SAGROW>
    % first nulls: |dnu_tot| * theta/2 = pi
    dl_null = 2*pi/(abs(dgv(ib,ig))*t*pi/180) * lambda0/w0;
    fprintf('  gap %3.0f nm, w_b %4.0f nm, theta %5.1f deg (arc %5.1f um): null spacing +/- %.1f nm\n', ...
        gaps(ig)*1e9, bus_widths(ib)*1e9, t, t*pi/180*ring.R*1e6, dl_null*1e9);
end
xlabel('\lambda [nm]'); ylabel('K [%]'); grid on; legend(leg,'Location','best');
title('pulley power coupling vs wavelength');

subplot(1,2,2); hold on;
[~, ibm] = min(abs(dnu(:,round(Ng/2))));
for ig = 1:Ng
    plot(theta_deg, 100*squeeze(Kmap(ibm,ig,:)));
end
yline(100*K_target,'--k');
xlabel('\theta [deg]'); ylabel('K [%]'); grid on;
legend([compose('g = %.0f nm', gaps*1e9), {'target'}], 'Location','best');
title(sprintf('K vs wrap angle, w_b = %.0f nm', bus_widths(ibm)*1e9));
print -dpng figure_pulley_zhuNR_3p4_h750

%% ======================================================================
function F = arcint(d, th)
% \int_{-th/2}^{th/2} exp(j d phi) dphi  (d may be an array, th scalar or array)
F = th .* sinc_(d.*th/2);
end
function y = sinc_(x)
y = ones(size(x));  nz = x ~= 0;  y(nz) = sin(x(nz))./x(nz);
end

function S = shift_mode(S, Rnew, k0)
% Rigidly move a prepared mode to a new centre radius (fields kept in the
% local frame rho - R; nu rescaled with radius, n_eff ~ unchanged).
d = Rnew - S.R;
S.qp.rho = S.qp.rho + d;  S.rho = S.rho + d;
S.R  = Rnew;  S.nu = S.n_eff*k0*Rnew;
end

function [C_rb, C_br] = concentric_overlap(SR, SB, ~)
% Cross-section overlaps of two concentric modes (same phi frame, same direction)
q = SR.qp;
[Er, Ep, Ez, ins] = ring_mode_eval(SB, q.rho, q.z);
if any(~ins), warning('ring core partly outside bus FEM domain'); end
C_rb = sum(q.w .* q.rho .* (conj(q.Er).*Er + conj(q.Ep).*Ep + conj(q.Ez).*Ez));
q = SB.qp;
[Er, Ep, Ez, ins] = ring_mode_eval(SR, q.rho, q.z);
if any(~ins), warning('bus core partly outside ring FEM domain'); end
C_br = sum(q.w .* q.rho .* (conj(q.Er).*Er + conj(q.Ep).*Ep + conj(q.Ez).*Ez));
end

function [S, ng] = mode_with_ng(lambda0, mr, mc, G, Nr_ring, Nz_ring, Nr_clad0, Nz_clad, pad_rho, dlam, fixb)
pad_z = 2*G.height;
Nr_clad = round(Nr_clad0 * (G.width + 2*pad_rho)/(5*G.width));
args = {mr, mc, G, Nr_ring, Nz_ring, Nr_clad, Nz_clad, pad_rho, pad_z};
s0 = solve_ring_fast(lambda0, args{:});
sm = solve_ring_fast(lambda0-dlam, args{:});
sp = solve_ring_fast(lambda0+dlam, args{:});
ng = s0.n_eff(1) - lambda0*(sp.n_eff(1) - sm.n_eff(1))/(2*dlam);
geom = struct('R',G.R,'width',G.width,'height',G.height,'lambda0',lambda0);
E = s0.E{1};  H = s0.H{1};
S = ring_mode_prepare(s0.rho_all, s0.z_all, s0.elements, s0.eps_elem, ...
    E(:,1), E(:,2), E(:,3), H(:,1), H(:,2), H(:,3), s0.n_eff(1), geom, ...
    struct('fix_boundary', fixb));
fprintf('  n_eff = %.5f, n_g = %.4f\n', S.n_eff, ng);
end
