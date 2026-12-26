#!/usr/bin/env python3
# Claude Science — the python cells of one conversation, exported 2026-12-26 09:40 UTC
# assembled by Claude Science from its record of each cell (the cell's code as read back after it ran) — the code that RAN, nothing re-derived but for ACCOUNT-ID-REMOVED, which stands for an account's folder in a path, and for a cell marked kept, which stands indented inside try/except and ends with the statement that failed; run it top to bottom in one interpreter

# ── cell 1 · run_kt3nh8x3rxtc0ce59p93zwxbkt · succeeded ─────────────────────────────────────────────
import os, time, pickle, urllib.request, shutil, h5py, numpy as np
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
D=os.environ['CS_WORKDIR']+'/.cache/'; os.makedirs(D,exist_ok=True)
B="https://dap.ceda.ac.uk/badc/deposited2021/chess-scape/data/"
T=Transformer.from_crs(4326,27700,always_xy=True)
sites={'Cambridgeshire':(52.35,0.05),'Vale of York':(53.95,-1.20),'Herefordshire':(52.10,-2.75),'Pembrokeshire':(51.80,-4.95),'East Lothian':(55.97,-2.80)}
def job(q):
    rcp,m,v=q; d=f"{rcp}_bias-corrected"; n=f"chess-scape_{d}_{m}_{v}_uk_1km_seasonal_19801201-20801130.nc"; p=D+n
    t=time.time()
    if not os.path.exists(p):
        with urllib.request.urlopen(f"{B}{d}/{m}/seasonal/{n}",timeout=120) as r, open(p+'.part','wb') as o: shutil.copyfileobj(r,o,1<<20)
        os.rename(p+'.part',p)
    print(q,round(time.time()-t),'s',flush=True); return q,p
qs=[('rcp85',m,v) for m in('01','04','06','15') for v in('tas','pr')]
with ThreadPoolExecutor(3) as ex: paths=dict(ex.map(job,qs))
S={}
for q,p in paths.items():
    with h5py.File(p,'r') as h:
        x,y=h['x'][:],h['y'][:]
        for n,(la,lo) in sites.items():
            e,no=T.transform(lo,la); S[q+(n,)]=h[q[2]][:,abs(y-no).argmin(),abs(x-e).argmin()].astype(float)
        u=h[q[2]].attrs['units']; tm=h['time'][:4]
    print(q,u,tm,[round(S[q+(n,)][2],6) for n in sites])
pickle.dump(S,open(D+'s85.pkl','wb'))

# ── cell 2 · run_qvmatgybck6ypj89bst2m16pef · succeeded ─────────────────────────────────────────────
qs2=[('rcp26',m,v) for m in('01','04','06','15') for v in('tas','pr')]
with ThreadPoolExecutor(3) as ex: p2=dict(ex.map(job,qs2))
for q,p in p2.items():
    with h5py.File(p,'r') as h:
        x,y=h['x'][:],h['y'][:]
        for n,(la,lo) in sites.items():
            e,no=T.transform(lo,la); S[q+(n,)]=h[q[2]][:,abs(y-no).argmin(),abs(x-e).argmin()].astype(float)
pickle.dump(S,open(D+'s.pkl','wb'))
yrs=np.arange(1981,2081)
def ser(r,m,n):
    t=S[(r,m,'tas',n)].reshape(100,4)-273.15; p=S[(r,m,'pr',n)].reshape(100,4)*86400*90
    return t[:,1:3].mean(1), p[:,2]   # Mar-Aug mean temp, Jun-Aug rain mm
W={'base':(2007,2026),'+5':(2022,2041),'+10':(2027,2046),'+20':(2037,2056)}
def wm(a,w): k=(yrs>=w[0])&(yrs<=w[1]); return a[k].mean()
M=('01','04','06','15'); pool={}
for r in('rcp26','rcp85'):
    for n in sites:
        out=[]
        for w in('+5','+10','+20'):
            dt=[];dp=[]
            for m in M:
                a,b=ser(r,m,n); dt.append(wm(a,W[w])-wm(a,W['base'])); dp.append(100*(wm(b,W[w])/wm(b,W['base'])-1))
            pool.setdefault((r,w),[]).append((dt,dp))
            out.append(f"{w}: dT {np.mean(dt):+.2f} [{min(dt):+.2f},{max(dt):+.2f}] rain {np.mean(dp):+.0f}% [{min(dp):+.0f},{max(dp):+.0f}]")
        sd=[ser(r,m,n) for m in M]
        k=(yrs>=2007)&(yrs<=2026)
        print(r,n,' | '.join(out),'| yr-yr SD T %.2f rain %.0f%%'%(np.mean([a[k].std(ddof=1) for a,b in sd]),np.mean([100*b[k].std(ddof=1)/b[k].mean() for a,b in sd])))
print()
for k_,v in pool.items():
    t=np.array([a for a,b in v]);p=np.array([b for a,b in v])
    print(k_,'mean dT %.2f range %.2f..%.2f; mean rain %.0f%% range %.0f..%.0f; rain drier in %d/%d'%(t.mean(),t.min(),t.max(),p.mean(),p.min(),p.max(),(p<0).sum(),p.size))

