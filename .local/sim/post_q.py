"""T-SIM-02: pulley scan at gaps 0.45-0.60 um: matched bus width, wrap angle to target for the 1.4 um (or nearest) bus and the nearest-matched bus."""
import numpy as np
import scipy.io as sio

c0=299792458
cases={'Q_ZhuD2NR':('Zhu D2 NR 1.4',3.81e6,1.4),'Q_ZhuD2RC':('Zhu D2 RC 1.4',0.38e6,1.4),'Q_ZhuD3NR':('Zhu D3 NR 3.4',3.29e6,1.4),'Q_ZhuD3RC':('Zhu D3 RC 1.8',0.25e6,1.4)}
for n,(lab,qe,wref) in cases.items():
    try: d=sio.loadmat(n+'.mat')
    except Exception as e: print('==',lab,'NO RESULT',type(e).__name__); continue
    bw=d['bus_widths'].ravel()*1e6; gaps=d['gaps'].ravel()*1e6; th=d['theta_deg'].ravel(); K=d['Kmap']; dnu=d['dnu']
    FSR=float(d['FSR'].ravel()[0]); w0=2*np.pi*c0/float(d['lambda0'].ravel()[0]); Kt=w0/(qe*FSR)
    print(f'== {lab}: FSR {FSR/1e9:.2f} GHz, target Qe {qe/1e6:g} M -> K {100*Kt:.3f} %; bus widths scanned: {np.round(bw,3).tolist()}')
    wpm=d['wpm'].ravel()
    ib_ref=int(np.argmin(abs(bw-wref)))
    for ig,g in enumerate(gaps):
        ibm=int(np.argmin(abs(dnu[:,ig])))
        out=[]
        for lbl,ib in ((f'bus {bw[ib_ref]:.2f}',ib_ref),(f'matched-grid {bw[ibm]:.2f}',ibm)):
            k=np.where(K[ib,ig,:]>=Kt)[0]
            out.append(f'{lbl}: '+(f'{th[k[0]]:.1f} deg' if len(k) else f'not reached (max K {100*K[ib,ig,:].max():.2f} %)'))
        w=wpm[ig]*1e6
        print(f'  gap {g:.2f}: matched width {"not in scan" if np.isnan(w) else f"{w:.3f} um"} | '+' | '.join(out))
