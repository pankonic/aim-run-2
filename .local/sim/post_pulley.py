"""Post-process the pulley .mat files: phase-matched bus width per gap, wrap angle for a target Qe, K at set wrap angles (bus 1.4 um vs matched)."""
import numpy as np
import scipy.io as sio

c0=299792458
cases={'P_ZhuD2NR_1p4':('Zhu D2 NR 1.4',[3.81e6]),'P_ZhuD2RC_1p4':('Zhu D2 RC 1.4',[0.38e6]),'P_TorresAux_1p4':('Torres aux 1.4',[50e6,0.83e6]),'P_ZhuD3NR_3p4':('Zhu D3 NR 3.4',[3.29e6]),'P_ZhuD3RC_1p8':('Zhu D3 RC 1.8',[0.25e6])}
for n,(lab,qes) in cases.items():
    d=sio.loadmat(n+'.mat'); bw=d['bus_widths'].ravel()*1e6; gaps=d['gaps'].ravel()*1e6; th=d['theta_deg'].ravel(); K=d['Kmap']; dnu=d['dnu']
    FSR=float(d['FSR'].ravel()[0]); w0=2*np.pi*c0/float(d['lambda0'].ravel()[0]); ring=d['ring']
    print(f'== {lab}: ring FSR {FSR/1e9:.2f} GHz, ng {float(d["ng_r"].ravel()[0]):.4f}')
    print('  phase-matched bus width (um) by gap:', {f'{g:.1f}':(None if np.isnan(w) else round(float(w)*1e6,3)) for g,w in zip(gaps,d['wpm'].ravel())})
    for qe in qes:
        Kt=w0/(qe*FSR)
        print(f'  Qe target {qe/1e6:g} M -> K target {100*Kt:.4f} %')
        for ig,g in enumerate(gaps):
            row=[]
            for lbl,ib in (('bus1.4',int(np.argmin(abs(bw-1.4)))),('matched',int(np.argmin(abs(dnu[:,ig])))) ):
                k=np.where(K[ib,ig,:]>=Kt)[0]
                row.append(f'{lbl} w={bw[ib]:.2f}: '+(f'{th[k[0]]:.1f} deg' if len(k) else 'not reached (max K %.3f %%)'%(100*K[ib,ig,:].max())))
            print(f'    gap {g:.1f}: '+' | '.join(row))
    # K at wrap angles
    for ig,g in enumerate(gaps[:3]):
        ib14=int(np.argmin(abs(bw-1.4))); ibm=int(np.argmin(abs(dnu[:,ig])))
        angs=[a for a in (5,10,20,30,45,60,90) if a<=th.max()]
        f=lambda ib:' '.join(f'{100*K[ib,ig,int(np.argmin(abs(th-a)))]:.4f}' for a in angs)
        print(f'  K%% at wrap {angs} gap {g:.1f}: bus1.4 -> {f(ib14)} ; matched(w={bw[ibm]:.2f}) -> {f(ibm)}')
