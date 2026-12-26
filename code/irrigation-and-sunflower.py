#!/usr/bin/env python3
# Claude Science — the python cells of one conversation, exported 2026-12-26 14:48 UTC
# assembled by Claude Science from its record of each cell (the cell's code as read back after it ran) — the code that RAN, nothing re-derived but for ACCOUNT-ID-REMOVED, which stands for an account's folder in a path, and for a cell marked kept, which stands indented inside try/except and ends with the statement that failed; run it top to bottom in one interpreter

# ── cell 1 · run_sg7ce97x5mhhje2wmtvfag0qz8 · succeeded ─────────────────────────────────────────────

import os, numpy as np, pandas as pd
T=os.environ['CS_WORKDIR']+'/.cache/mon'
LAT={'Kent':51.25,'Norfolk':52.70,'Cambridgeshire':52.35,'Herefordshire':52.10,'Devon':50.75,'Vale of Glamorgan':51.45,'Pembrokeshire':51.80,'Cheshire':53.10,'Vale of York':53.95,'Ayrshire':55.50,'East Lothian':55.97,'Aberdeenshire':57.35}
S=list(LAT); rd=lambda t: pd.read_pickle(f'{T}/{t}.pkl')[0]
OY=range(2006,2026); DM=np.array([31,28.25,31,30,31,30,31,31,30,31,30,31]); MID=np.array([15,46,75,105,136,166,197,228,258,289,319,350])
obs={v:{s:np.array([rd(f'obs_{o}_{y}')[s] for y in OY]) for s in S} for v,o in [('x','tasmax'),('n','tasmin'),('r','rainfall')]}
F=[(r,m) for r in('rcp26','rcp85') for m in('01','04','06','15')]; mod={}
for r,m in F:
    for v,o in [('x','tasmax'),('n','tasmin'),('r','pr')]:
        d=rd(f'{r}_{m}_{o}')
        for s in S:
            a=d[s][1:1+99*12].reshape(99,12); mod[r,m,v,s]=a-273.15 if v!='r' else a*86400*DM
win=lambda a,y0,y1:a[y0-1981:y1-1981+1]; W={'next 10 years':(2027,2046),'around 2046':(2037,2056)}
def series(s,f=None,w=None):
    x,n,r=(obs[v][s].copy() for v in 'xnr')
    if f:
        g=lambda v,p:win(mod[f[0],f[1],v,s],*p).mean(0); b=(2006,2025)
        x=x+g('x',W[w])-g('x',b); n=n+g('n',W[w])-g('n',b); r=r*g('r',W[w])/g('r',b)
    return x,n,r
def ra(lat):
    p=np.radians(lat); dr=1+.033*np.cos(2*np.pi*MID/365); d=.409*np.sin(2*np.pi*MID/365-1.39); w=np.arccos(-np.tan(p)*np.tan(d))
    return 24*60/np.pi*.082*dr*(w*np.sin(p)*np.sin(d)+np.cos(p)*np.cos(d)*np.sin(w))*.408
def pet(x,n,lat): return .0023*ra(lat)*((x+n)/2+17.8).clip(0)*np.sqrt((x-n).clip(0))*DM
def psmd(x,n,r,lat,k=1):
    e=pet(x,n,lat)*k; D=np.zeros(len(x)); m=np.zeros(len(x))
    for j in range(12): D=np.clip(D+e[:,j]-r[:,j],0,None); m=np.maximum(m,D)
    return m
n0=pd.DataFrame({s:{'PETyr':pet(obs['x'][s],obs['n'][s],LAT[s]).sum(1).mean(),'rain':obs['r'][s].sum(1).mean(),'PSMDmean':psmd(*series(s),LAT[s]).mean(),'PSMD4in5':np.quantile(psmd(*series(s),LAT[s]),.8)} for s in S}).T.round(0); print(n0)
for s in ('Norfolk','Cambridgeshire'):
    print(s,'model 1981-2000 mean PSMD',np.round([psmd(*[win(mod[f[0],f[1],v,s],1981,2000) for v in 'xnr'],LAT[s]).mean() for f in F]))
# sunflower
wf=np.array([0,0,0,15,31,30,31,31,30,0,0,0.])
def sun(x,n): return (np.clip((x+n)/2-6,0,None)*wf).sum(1)
print(pd.DataFrame({s:{'now yrs in 10 >=1400':(sun(*series(s)[:2])>=1400).mean()*10,**{f'{w} runs suit/poss/uns':'/'.join(map(str,[sum(q>=.8 for q in Q),sum(.5<=q<.8 for q in Q),sum(q<.5 for q in Q)])) for w in W for Q in [[(sun(*series(s,f,w)[:2])>=1400).mean() for f in F]]}} for s in S}).T)

# ── cell 2 · run_b1tddwgz6fmgy3ntxwq8x19rv3 · succeeded ─────────────────────────────────────────────

import subprocess, h5py, pyproj
B='https://dap.ceda.ac.uk/badc/deposited2021/chess-scape/data/rcp85_bias-corrected/01/monthly/chess-scape_rcp85_bias-corrected_01_{}_uk_1km_monthly_19801201-20801130.nc'
LON=dict(zip(['Kent','Norfolk','Cambridgeshire','Herefordshire','Devon','Vale of Glamorgan','Pembrokeshire','Cheshire','Vale of York','Ayrshire','East Lothian','Aberdeenshire'],[.55,1.10,.05,-2.75,-3.40,-3.45,-4.95,-2.60,-1.20,-4.50,-2.80,-2.35]))
tr=pyproj.Transformer.from_crs(4326,27700,always_xy=True); V={}
for v in ['rsds','hurs','sfcWind']:
    out=f'{T}/rcp85_01_{v}.pkl'
    if not os.path.exists(out):
        p=f'{T}/{v}.nc'; c=subprocess.run(['curl','-sSfL','--retry','2','-o',p,B.format(v)],capture_output=True,text=True); 
        if c.returncode: print(v,c.stderr); continue
        with h5py.File(p) as f:
            x,y=f['x'][:],f['y'][:]; o={}
            for s in S:
                e,n=tr.transform(LON[s],LAT[s]); o[s]=f[v][:,np.abs(y-n).argmin(),np.abs(x-e).argmin()].astype(float)
            pd.to_pickle((o,str(f[v].attrs.get('units')),0,0),out)
        os.remove(p)
    V[v]=pd.read_pickle(out)[0]; print(v,pd.read_pickle(out)[1],V[v]['Kent'][:3])

# ── cell 3 · run_22dc914hvntb1yefpv5dbrx557 · succeeded ─────────────────────────────────────────────

def pm(s,y0,y1):
    g=lambda a:win(a[1:1+1188].reshape(99,12),y0,y1); x=win(mod['rcp85','01','x',s],y0,y1); n=win(mod['rcp85','01','n',s],y0,y1); t=(x+n)/2
    Rs=g(V['rsds'][s])*.0864; RH=g(V['hurs'][s]); u=g(V['sfcWind'][s])*4.87/np.log(67.8*10-5.42); 
    es=(.6108*np.exp(17.27*x/(x+237.3))+.6108*np.exp(17.27*n/(n+237.3)))/2; ea=es*np.clip(RH,0,100)/100; Rso=.75*ra(LAT[s])/.408
    Rnl=4.903e-9*(((x+273.16)**4+(n+273.16)**4)/2)*(.34-.14*np.sqrt(ea))*(1.35*np.clip(Rs/Rso,.25,1)-.35); Rn=.77*Rs-Rnl
    D=4098*.6108*np.exp(17.27*t/(t+237.3))/(t+237.3)**2; gm=.0665
    return np.clip((.408*D*Rn+gm*900/(t+273)*u*(es-ea))/(D+gm*(1+.34*u)),0,None)*DM
def hg(s,y0,y1): return pet(win(mod['rcp85','01','x',s],y0,y1),win(mod['rcp85','01','n',s],y0,y1),LAT[s])
K={}
for s in S:
    q=lambda a:a[:,3:9].sum(1).mean(); K[s]=q(pm(s,2006,2025))/q(hg(s,2006,2025)); print(s,'Apr-Sep PM',round(q(pm(s,2006,2025))),'ratio now',round(K[s],2),'2046',round(q(pm(s,2037,2056))/q(hg(s,2037,2056)),2))
def D2(s,f=None,w=None): return psmd(*series(s,f,w),LAT[s],K[s])
for s in('Norfolk','Cambridgeshire'): print(s,'1981-2000 calibrated mean PSMD',np.round([psmd(*[win(mod[f[0],f[1],v,s],1981,2000) for v in 'xnr'],LAT[s],K[s]).mean() for f in F[:4]]))
Z=np.array([75,100,125,150,175,200]); TB={'Maincrop potatoes':[150,165,185,200,220,235,255],'Field vegetables':[100,115,130,145,155,170,185],'Sugar beet':[85,100,115,130,145,160,175],'Early potatoes':[40,45,50,50,55,60,65]}
o=[]
for s in S:
    r={'site':s,'now':D2(s).mean()}
    for w in W: a=[D2(s,f,w).mean() for f in F]; r[w]=np.mean(a); r[w+' lo']=min(a); r[w+' hi']=max(a)
    r['zone now']=int(np.searchsorted(Z,r['now'],side='right'))+1; r['zone 2046']='-'.join(str(int(np.searchsorted(Z,r['around 2046'+q],side='right'))+1) for q in(' lo',' hi')); o.append(r)
print(pd.DataFrame(o).set_index('site').round(0).to_string())
# sunflower table
for w in W: print(w,{s:'/'.join(map(str,[sum(q>=.8 for q in Q),sum(.5<=q<.8 for q in Q),sum(q<.5 for q in Q)])) for s in S for Q in [[(sun(*series(s,f,w)[:2])>=1400).mean() for f in F]]})
print('now',{s:round((sun(*series(s)[:2])>=1400).mean()*10,1) for s in S})

# ── cell 4 · run_57rg9jk0xsmgrqvk8bgvspdde4 · succeeded ─────────────────────────────────────────────

import os, pandas as pd, numpy as np
src='crop-rules/ratings-12-locations.csv'; st=os.stat(src); print(st.st_size, pd.Timestamp(st.st_mtime,unit='s'))
A=pd.read_csv(src,dtype=str); old=A.copy()
os.makedirs('crop-rules',exist_ok=True); os.makedirs('draft-pages/_tables',exist_ok=True)
def rs(q): return 'Suits' if q>=.8 else 'Possible' if q>=.5 else 'Unsuitable'
em={'rcp26':'low','rcp85':'high'}
new={(s,'now','-','observed 2006-2025'):rs((sun(*series(s)[:2])>=1400).mean()) for s in S}
for w in W:
    for f in F:
        for s in S: new[s,w,f[1],em[f[0]]]=rs((sun(*series(s,f,w)[:2])>=1400).mean())
m=A.crop=='Sunflower'
A.loc[m,'rating']=[new[k] for k in zip(A.site[m],A.period[m],A.run[m],A.emissions[m])]
print('sunflower rows',m.sum(),'changed',(A.rating!=old.rating).sum(),'other rows changed',(A.rating[~m]!=old.rating[~m]).sum())
A.to_csv('crop-rules/ratings-12-locations-2.csv',index=False)
CR=['Wheat medium','Potatoes medium','Forage maize','Soya','Sunflower','Wine grapes']; HD=['Winter wheat','Potatoes','Forage maize','Soya','Sunflower','Wine grapes']
def cell(g):
    if len(g)==1: return g.iloc[0]
    c=g.value_counts(); 
    return f'{c.index[0]}, {c.iloc[0]} of 8' if c.iloc[0]>=6 else 'Too close to call: '+', '.join(f'{c[k]} {k.lower()}' for k in('Suits','Possible','Unsuitable') if k in c)
md=lambda h,rows:'| '+' | '.join(h)+' |\n|'+' --- |'*len(h)+'\n'+''.join('| '+' | '.join(map(str,r))+' |\n' for r in rows)
cls={'Suits':'r-suits','Possible':'r-possible','Unsuitable':'r-unsuitable','Too close':'r-close'}
tag=lambda t:f"[{t}]{{.{next(v for k,v in cls.items() if t.startswith(k))}}}"
for per,fn in [('now','now'),('next 10 years','next10'),('around 2046','2046')]:
    t=A[A.period==per].groupby(['site','crop']).rating.apply(cell).unstack()
    open(f'draft-pages/_tables/{fn}.md','w').write(md(['Location']+HD,[[s]+[tag(t.loc[s,c]) for c in CR] for s in S]))
    print(per,{s:t.loc[s,'Sunflower'] for s in S})
    if per=='now' or per=='around 2046':
        l=t[['Wheat light','Potatoes light']]; print(l.loc[S].to_string())
# dryness and need
rows=[];csv=[]
for s in S:
    n0=D2(s).mean(); a=[D2(s,f,'around 2046').mean() for f in F]; b=[D2(s,f,'next 10 years').mean() for f in F]
    z=lambda v:int(np.searchsorted(Z,v,side='right'))
    r={'site':s,'dryness_now_mm':round(n0),'dryness_next10_low':round(min(b)),'dryness_next10_high':round(max(b)),'dryness_2046_low':round(min(a)),'dryness_2046_high':round(max(a))}
    for c,v in TB.items(): r[c+' now mm']=v[z(n0)]; r[c+' 2046 low mm']=v[z(min(a))]; r[c+' 2046 high mm']=v[z(max(a))]
    r['beyond_published_table_now']=n0>200; r['beyond_published_table_2046_high']=max(a)>200; csv.append(r)
    p=lambda c,q:str(TB[c][z(q)])+('+' if q>200 else '')
    def rg(c):
        lo,hi=p(c,min(a)),p(c,max(a)); return lo if lo==hi else f'{lo} to {hi}'
    rows.append([s,round(n0),f'{round(min(a))} to {round(max(a))}']+[x for c in ('Maincrop potatoes','Field vegetables','Sugar beet','Early potatoes') for x in (p(c,n0),rg(c))])
W2=pd.DataFrame(csv); W2.to_csv('crop-rules/irrigation-need-12-locations.csv',index=False)
open('draft-pages/_tables/dryness.md','w').write(md(['Location','Now (mm)','Around 2046 (mm)'],[r[:3] for r in rows]))
open('draft-pages/_tables/need.md','w').write(md(['Location','Maincrop potatoes now','Maincrop 2046','Field vegetables now','Vegetables 2046','Sugar beet now','Sugar beet 2046'],[[r[0]]+r[3:9] for r in rows]))
print(open('draft-pages/_tables/dryness.md').read()); print(open('draft-pages/_tables/need.md').read()); print(os.getcwd())

