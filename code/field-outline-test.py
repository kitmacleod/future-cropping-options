#!/usr/bin/env python3
# Claude Science — the python cells of one conversation, exported 2026-12-26 12:22 UTC
# assembled by Claude Science from its record of each cell (the cell's code as read back after it ran) — the code that RAN, nothing re-derived but for ACCOUNT-ID-REMOVED, which stands for an account's folder in a path, and for a cell marked kept, which stands indented inside try/except and ends with the statement that failed; run it top to bottom in one interpreter

# ── cell 1 · run_cavfeft34b4z16a0bzhs93ces3 · succeeded ─────────────────────────────────────────────

import urllib.request, io, os, re, time, numpy as np, pyarrow as pa, pyarrow.parquet as pq, shapely
from shapely import STRtree
from pyproj import Transformer
from concurrent.futures import ThreadPoolExecutor
D=os.environ['CS_WORKDIR']+'/.cache/'
class RF(io.RawIOBase):
    def __init__(s,u):
        s.u=u; s.p=0; s.n=int(urllib.request.urlopen(urllib.request.Request(u,method='HEAD'),timeout=60).headers['Content-Length'])
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o; return s.p
    def read(s,k=-1):
        if k<0: k=s.n-s.p
        if k<=0 or s.p>=s.n: return b''
        for a in range(4):
            try:
                b=urllib.request.urlopen(urllib.request.Request(s.u,headers={'Range':f'bytes={s.p}-{min(s.p+k,s.n)-1}'}),timeout=120).read(); break
            except Exception:
                if a==3: raise
                time.sleep(2)
        s.p+=len(b); return b
    def readinto(s,buf): b=s.read(len(buf)); buf[:len(b)]=b; return len(b)
sq={'Cambridgeshire arable':(540000,250000),'Lincolnshire arable':(500000,360000),'Vale of York mixed':(450000,460000),'Herefordshire mixed':(340000,240000),'Devon grass':(280000,110000),'Cheshire grass':(360000,360000)}
fwd=Transformer.from_crs(27700,4326,always_xy=True); inv=Transformer.from_crs(4326,27700,always_xy=True)
def ll(e,n):
    b=np.array([fwd.transform(e+a*1e4,n+b*1e4) for a in(0,1) for b in(0,1)]); return (*b.min(0),*b.max(0))
B={k:ll(*v) for k,v in sq.items()}
G={k:[] for k in sq}
for z in (30,31):
    u=f'https://data.source.coop/ftw/global-data-2e/vector/2025/zone={z}/utm{z}.parquet'
    f=pq.ParquetFile(RF(u)); md=f.metadata; names=f.schema_arrow.names; print(z,md.num_rows,md.num_row_groups,names[:20])
    ix={md.row_group(0).column(i).path_in_schema:i for i in range(md.num_columns)}
    st=lambda r,c:md.row_group(r).column(ix[c]).statistics
    bb=np.array([[st(r,'bbox.xmin').min,st(r,'bbox.ymin').min,st(r,'bbox.xmax').max,st(r,'bbox.ymax').max] for r in range(md.num_row_groups)])
    for k,b in B.items():
        rg=np.where((bb[:,0]<b[2])&(bb[:,2]>b[0])&(bb[:,1]<b[3])&(bb[:,3]>b[1]))[0]
        if not len(rg): continue
        cols=['geometry']+(['score'] if 'score' in names else [])
        t=f.read_row_groups([int(r) for r in rg],columns=cols)
        g=shapely.from_wkb(t['geometry'].combine_chunks().cast(pa.binary()) .to_numpy(zero_copy_only=False)); m=shapely.intersects(g,shapely.box(*b)); print(z,k,len(rg),'groups',m.sum()); G[k].append(g[m])
W="https://environment.data.gov.uk/geoservices/datasets/93a2433d-054a-484c-aec4-4e2ce9d7f2a9/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=dataset-93a2433d-054a-484c-aec4-4e2ce9d7f2a9:RPA_Parcel_Points_England&srsName=EPSG:27700&outputFormat=application/gml%2Bxml;%20version=3.2"
def pts(e,n):
    out=[];s=0
    while True:
        x=urllib.request.urlopen(W+f"&bbox={e},{n},{e+10000},{n+10000},urn:ogc:def:crs:EPSG::27700&count=2000&startIndex={s}&sortBy=id",timeout=120).read().decode()
        q=re.findall(r'<gml:pos[^>]*>([\d.]+) ([\d.]+)',x); out+=q
        if len(q)<2000: return np.unique(np.array(out,float),axis=0)
        s+=2000
uk=shapely.from_wkb(pq.read_table(D+'ukfields.parquet',columns=['geometry'])['geometry'].to_numpy(zero_copy_only=False))
P={k:pts(*v) for k,v in sq.items()}
FT={k:(shapely.transform(np.concatenate(G[k]),lambda a:np.column_stack(inv.transform(a[:,0],a[:,1]))) if G[k] else np.array([])) for k in sq}
uks=float(np.nanmax(shapely.bounds(uk[:1000]))); print('ukfields max coord',uks); tu=STRtree(uk)
def score(k,g):
    e,n=sq[k]; tr=STRtree(g); q=shapely.points(P[k]); i,j=tr.query(q,predicate='within'); c=np.bincount(j,minlength=len(g)); one=np.unique(i[c[j]==1]).size
    ins=tr.query(shapely.box(e,n,e+1e4,n+1e4),predicate='contains'); ar=shapely.area(g[ins])/1e4; N=len(q)
    return f"inside {100*np.unique(i).size/N:.0f}%, alone {100*one/N:.0f}%, outlines {len(ins)}, median {np.median(ar):.1f} ha, holding 0/1/2+ {100*(c[ins]==0).mean():.0f}/{100*(c[ins]==1).mean():.0f}/{100*(c[ins]>1).mean():.0f}%, cover {ar.sum()/100:.0f}%"
for k,(e,n) in sq.items():
    print(k,len(P[k]),'parcels'); print('   FTW2025 ',score(k,FT[k])); print('   UKFields',score(k,uk[tu.query(shapely.box(e-2000,n-2000,e+12000,n+12000),predicate='intersects')]))

