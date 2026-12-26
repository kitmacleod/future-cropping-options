#!/usr/bin/env python3
# Claude Science — the python cells of one conversation, exported 2026-12-26 10:08 UTC
# assembled by Claude Science from its record of each cell (the cell's code as read back after it ran) — the code that RAN, nothing re-derived but for ACCOUNT-ID-REMOVED, which stands for an account's folder in a path, and for a cell marked kept, which stands indented inside try/except and ends with the statement that failed; run it top to bottom in one interpreter

# ── cell 1 · run_wncp8dt8f7t6am7erbfn5z7zwd · succeeded ─────────────────────────────────────────────

import os, subprocess, numpy as np, pandas as pd, h5py, pyproj, time, traceback
from concurrent.futures import ThreadPoolExecutor
C=os.environ['CS_WORKDIR']+'/.cache'; T=C+'/mon'; os.makedirs(T,exist_ok=True)
SITES={'Kent':(51.25,0.55),'Norfolk':(52.70,1.10),'Cambridgeshire':(52.35,0.05),'Herefordshire':(52.10,-2.75),
'Devon':(50.75,-3.40),'Vale of Glamorgan':(51.45,-3.45),'Pembrokeshire':(51.80,-4.95),'Cheshire':(53.10,-2.60),
'Vale of York':(53.95,-1.20),'Ayrshire':(55.50,-4.50),'East Lothian':(55.97,-2.80),'Aberdeenshire':(57.35,-2.35)}
tr=pyproj.Transformer.from_crs(4326,27700,always_xy=True)
EN={k:tr.transform(v[1],v[0]) for k,v in SITES.items()}
B='https://dap.ceda.ac.uk/badc/deposited2021/chess-scape/data'
H='https://dap.ceda.ac.uk/badc/ukmo-hadobs/data/insitu/MOHC/HadOBS/HadUK-Grid/v1.3.2.ceda/1km'
def get(url,p):
    for i in range(3):
        if subprocess.run(['curl','-sSfL','--retry','3','-o',p,url]).returncode==0: return
    raise RuntimeError('download '+url)
def pts(p,var):
    with h5py.File(p,'r') as f:
        xn='x' if 'x' in f else 'projection_x_coordinate'; yn='y' if 'y' in f else 'projection_y_coordinate'
        x=f[xn][:]; y=f[yn][:]; d=f[var]; o={}
        if x.ndim==2: x=x[0]; y=y[:,0]
        for k,(e,n) in EN.items():
            v=d[:,np.abs(y-n).argmin(),np.abs(x-e).argmin()].astype(float); v[np.abs(v)>1e10]=np.nan; v[v==-99999]=np.nan; o[k]=v
        return o,d.attrs.get('units'),x[0],y[0]
def job(j):
    kind,tag,url,var=j; out=f'{T}/{tag}.pkl'
    if os.path.exists(out): return tag,'cached'
    p=f'{T}/{tag}.nc'
    try:
        get(url,p); r=pts(p,var); pd.to_pickle(r,out); return tag,'ok'
    except Exception as e: return tag,repr(e)
    finally:
        if os.path.exists(p): os.remove(p)
J=[]
for v in ['tasmax','tasmin','rainfall']:
    for y in range(2006,2026): J.append(('o',f'obs_{v}_{y}',f'{H}/{v}/mon/v20260512/{v}_hadukgrid_uk_1km_mon_{y}01-{y}12.nc',v))
for r in ['rcp26','rcp85']:
    for m in ['01','04','06','15']:
        for v in ['tasmax','tasmin','pr']: J.append(('m',f'{r}_{m}_{v}',f'{B}/{r}_bias-corrected/{m}/monthly/chess-scape_{r}_bias-corrected_{m}_{v}_uk_1km_monthly_19801201-20801130.nc',v))
for y in (2010,2011,2012):
    for mo in range(4,11):
        for v in ['tasmax','tasmin']: J.append(('d',f'day_{v}_{y}_{mo:02d}',f'{B}/rcp85_bias-corrected/01/daily/{v}/chess-scape_rcp85_bias-corrected_01_{v}_uk_1km_daily_{y}{mo:02d}01-{y}{mo:02d}30.nc',v))
t=time.time()
with ThreadPoolExecutor(4) as ex: R=list(ex.map(job,J))
bad=[r for r in R if r[1] not in('ok','cached')]; print(len(R),'files',len(bad),'bad',bad[:4],round(time.time()-t),'s')
for tg in ['obs_tasmax_2025','obs_rainfall_2025','rcp85_01_tasmax','rcp85_01_pr','day_tasmax_2010_07']:
    if os.path.exists(f'{T}/{tg}.pkl'):
        o,u,x0,y0=pd.read_pickle(f'{T}/{tg}.pkl'); print(tg,u,x0,y0,len(o['Kent']),{k:np.round(v[:12],5)[6] if len(v)>=12 else v.mean() for k,v in o.items()}, sum(np.isnan(v).any() for v in o.values()))

# ── cell 2 · run_a4f63y1ttd1paxg30p2egvq2zg · succeeded ─────────────────────────────────────────────

import os, numpy as np, pandas as pd
T=os.environ['CS_WORKDIR']+'/.cache/mon'
S=['Kent','Norfolk','Cambridgeshire','Herefordshire','Devon','Vale of Glamorgan','Pembrokeshire','Cheshire','Vale of York','Ayrshire','East Lothian','Aberdeenshire']
rd=lambda t: pd.read_pickle(f'{T}/{t}.pkl')[0]
OY=range(2006,2026); DM=np.array([31,28.25,31,30,31,30,31,31,30,31,30,31])
obs={v:{s:np.array([rd(f'obs_{o}_{y}')[s] for y in OY]) for s in S} for v,o in [('x','tasmax'),('n','tasmin'),('r','rainfall')]}   # year x month
F=[(r,m) for r in('rcp26','rcp85') for m in('01','04','06','15')]
mod={}
for r,m in F:
    for v,o in [('x','tasmax'),('n','tasmin'),('r','pr')]:
        d=rd(f'{r}_{m}_{o}')
        for s in S:
            a=d[s][1:1+99*12].reshape(99,12)   # Jan 1981 on
            mod[r,m,v,s]=a-273.15 if v!='r' else a*86400*DM
win=lambda a,y0,y1:a[y0-1981:y1-1981+1]
W={'next 10 years':(2027,2046),'around 2046':(2037,2056)}
def series(s,f=None,w=None):
    x,n,r=(obs[v][s].copy() for v in 'xnr')
    if f:
        g=lambda v,p:win(mod[f[0],f[1],v,s],*p).mean(0); b=(2006,2025)
        x=x+g('x',W[w])-g('x',b); n=n+g('n',W[w])-g('n',b); r=r*g('r',W[w])/g('r',b)
    return x,n,r
def chu(x,n):
    a=np.clip(x-10,0,None); return (np.clip(3.33*a-0.084*a**2,0,None)+1.8*np.clip(n-4.4,0,None))/2
# check: heat units from monthly means vs from daily values
E=[]
for s in S:
    for y in (2010,2011,2012):
        for mo in range(4,11):
            x=rd(f'day_tasmax_{y}_{mo:02d}')[s]-273.15; n=rd(f'day_tasmin_{y}_{mo:02d}')[s]-273.15; t=(x+n)/2
            E.append((s,y,mo,chu(x,n).mean(),chu(x.mean(),n.mean()),np.clip(t-6,0,None).mean(),max(t.mean()-6,0)))
E=pd.DataFrame(E,columns='s y mo d m g6d g6m'.split())
h=E.groupby(['s','y'])[['d','m','g6d','g6m']].sum()*30
print('Apr-Oct heat units daily vs monthly: mean ratio',(h.m/h.d).mean().round(3),'range',(h.m/h.d).min().round(3),(h.m/h.d).max().round(3),'diff',(h.m-h.d).mean().round(0)); e2=E[E.mo.between(5,9)].groupby(['s','y'])[['d','m','g6d','g6m']].sum()*30
print('May-Sep: CHU diff',(e2.m-e2.d).mean().round(0),(e2.m-e2.d).min().round(0),(e2.m-e2.d).max().round(0),' dd6 diff',(e2.g6m-e2.g6d).mean().round(1))
corr=(E.assign(k=E.d-E.m).groupby('mo').k.mean()); print('per-day correction',corr.round(2).to_dict())
AP={'medium':{'w':.18*250+.16*250+.10*700,'p':.18*250+.16*450},'light':{'w':.13*250+.09*250+.06*700,'p':.13*250+.09*450}}; print(AP)
def measures(x,n,r):
    c=chu(x,n)
    for mo,k in corr.items(): c[:,mo-1]+=k
    t=(x+n)/2; o={}
    wf=np.array([0,0,0,15,31,30,31,31,30,15,0,0.]); wm=np.array([0,0,0,0,31,30,31,31,30,0,0,0.])
    o['maizeCHU']=(c*wf).sum(1); o['soyaCHU']=(c*wm).sum(1); o['sunDD']=(np.clip(t-6,0,None)*wm).sum(1)
    o['GST']=(t[:,3:10]*DM[3:10]).sum(1)/DM[3:10].sum()
    ats=(np.clip(t[:,3:9],0,None)*DM[3:9]).sum(1); asr=r[:,3:9].sum(1); o['ATS']=ats;o['ASR']=asr
    o['at0']=(np.clip(t[:,:6],0,None)*DM[:6]).sum(1)
    MD=lambda a,b,k,q,z:np.clip(a-b*np.log10(q)+k*z,0,None)
    for soil in AP:
        o['w_'+soil]=AP[soil]['w']-MD(325.4,162.3,.08022,asr,ats); o['p_'+soil]=AP[soil]['p']-MD(326.4,196.5,.1127,asr,ats)
        o['wm_'+soil]=AP[soil]['w']-MD(325.4,162.3,.08022,asr.mean(),ats.mean()); o['pm_'+soil]=AP[soil]['p']-MD(326.4,196.5,.1127,asr.mean(),ats.mean())
    return o
def rate(o):
    q=lambda a,l:(a>=l).mean(); R={}
    two=lambda a,hi,lo:'S' if q(a,hi)>=.8 else 'P' if q(a,lo)>=.8 else 'U'
    R['Forage maize']=two(o['maizeCHU'],2750,2500); R['Soya']=two(o['soyaCHU'],2600,2300); R['Wine grapes']=two(o['GST'],14,13)
    k=q(o['sunDD'],1500); R['Sunflower']='S' if k>=.8 else 'P' if k>=.5 else 'U'
    for z in AP:
        R['Wheat '+z]='S' if o['wm_'+z]>=-20 else 'P' if o['wm_'+z]>=-50 else 'U'
        R['Potatoes '+z]='U' if o['at0'].mean()<1125 else 'S' if o['pm_'+z]>=-30 else 'P'
    return R
rows=[];ME=[]
for s in S:
    for per in ['now']+list(W):
        for f in ([None] if per=='now' else F):
            o=measures(*series(s,f,per if f else None)); 
            for c,v in rate(o).items(): rows.append((s,per,f[0] if f else '-',f[1] if f else '-',c,v))
            ME.append(dict(site=s,per=per,rcp=f[0] if f else '-',run=f[1] if f else '-',**{k:np.mean(v) for k,v in o.items()},ge2500=(o['maizeCHU']>=2500).mean()*10,ge2750=(o['maizeCHU']>=2750).mean()*10,s2300=(o['soyaCHU']>=2300).mean()*10,s2600=(o['soyaCHU']>=2600).mean()*10,sun=(o['sunDD']>=1500).mean()*10,g13=(o['GST']>=13).mean()*10,g14=(o['GST']>=14).mean()*10,wdry_med=(o['w_medium']<-50).mean()*10,wdry_light=(o['w_light']<-50).mean()*10))
R=pd.DataFrame(rows,columns='site per rcp run crop rating'.split()); ME=pd.DataFrame(ME); pd.to_pickle((R,ME),T+'/../ratings.pkl')
pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
def cell(g): 
    c=g.rating.value_counts(); return ' '.join(f'{k}{c[k]}' for k in 'SPU' if k in c)
print(R.groupby(['crop','per','site']).apply(cell,include_groups=False).unstack('site')[S].to_string())
print(ME[ME.per=='now'].set_index('site').drop(columns=['per','rcp','run']).round(1).T.to_string())
print(ME[ME.per!='now'].groupby(['per','rcp','site'])[['maizeCHU','soyaCHU','sunDD','GST','ASR','pm_medium','wm_medium','wm_light']].mean().round(1).to_string())
# model own baseline vs observed
for s in S[:3]+S[-2:]:
    b=[measures(*[win(mod[f[0],f[1],v,s],2006,2025) for v in 'xnr']) for f in F]; print(s,'model baseline CHU,GST,ASR',np.round([np.mean([q[k].mean() for q in b]) for k in('maizeCHU','GST','ASR')],1))

# ── cell 3 · run_tvenk5j5w7sprafk2h0dk9bbxy · succeeded ─────────────────────────────────────────────

_m=measures
def measures(x,n,r):
    o=_m(x,n,r); c=chu(x,n)
    for mo,k in corr.items(): c[:,mo-1]+=k
    o['soyaMay1']=o['soyaCHU']; o['soyaCHU']=o['soyaMay1']-15*c[:,4]   # count from 16 May (emergence), not 1 May
    return o
rows=[];ME=[]
for s in S:
    for per in ['now']+list(W):
        for f in ([None] if per=='now' else F):
            o=measures(*series(s,f,per if f else None)); fr=f or('-','-')
            for c,v in rate(o).items(): rows.append((s,per,*fr,c,v))
            ME.append(dict(site=s,per=per,rcp=fr[0],run=fr[1],**{k:np.mean(v) for k,v in o.items()},s2300=(o['soyaCHU']>=2300).mean()*10,s2600=(o['soyaCHU']>=2600).mean()*10,s2600_may1=(o['soyaMay1']>=2600).mean()*10,wdry_medium=(o['w_medium']<-50).mean()*10,wdry_light=(o['w_light']<-50).mean()*10,sun=(o['sunDD']>=1500).mean()*10,g14=(o['GST']>=14).mean()*10,m2750=(o['maizeCHU']>=2750).mean()*10))
R=pd.DataFrame(rows,columns='site period rcp run crop rating'.split()); ME=pd.DataFrame(ME)
WD={'S':'Suits','P':'Possible','U':'Unsuitable'}
CR=['Wheat medium','Potatoes medium','Forage maize','Soya','Sunflower','Wine grapes','Wheat light','Potatoes light']
def cell(g):
    c=g.rating.value_counts()
    if len(g)==1: return WD[g.rating.iloc[0]]
    t=c.index[0]; return f'{WD[t]}, {c.iloc[0]} of 8' if c.iloc[0]>=6 else 'Too close to call ('+', '.join(f'{c[k]} {WD[k].lower()}' for k in 'SPU' if k in c)+')'
for per in ['now']+list(W):
    t=R[R.period==per].groupby(['site','crop']).apply(cell,include_groups=False).unstack().loc[S,CR]; print('\n##',per); print('| Location | '+' | '.join(CR)+' |'); print('|'+' --- |'*(len(CR)+1))
    for s,r in t.iterrows(): print(f'| {s} | '+' | '.join(r)+' |')
print(ME[ME.per=='now'].set_index('site')[['soyaCHU','s2300','s2600','s2600_may1','sun','g14','m2750','ASR','wm_medium','wm_light','pm_medium','pm_light','wdry_medium','wdry_light','at0']].round(1).to_string())
print(ME[ME.per!='now'].groupby(['per','site'])[['s2300','s2600','wdry_light','wdry_medium','pm_medium','sun','g14']].mean().round(1).to_string())
q=ME[ME.per!='now'].groupby(['per','rcp'])['wdry_light'].mean(); print(q)
os.makedirs('crop-rules',exist_ok=True)
out=R.assign(rating=R.rating.map(WD),period=R.period,emissions=R.rcp.map({'-':'observed 2006-2025','rcp26':'low','rcp85':'high'})).drop(columns='rcp'); out.to_csv('crop-rules/ratings-12-locations.csv',index=False); print(len(out), os.getcwd())

