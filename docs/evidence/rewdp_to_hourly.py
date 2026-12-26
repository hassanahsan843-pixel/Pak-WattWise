import sys,re,glob,os
import pandas as pd, numpy as np
from concurrent.futures import ProcessPoolExecutor
def one(f):
    d=pd.read_csv(f,usecols=[0,1]);d.columns=['t','kw']
    d['t']=pd.to_datetime(d.t,format='mixed',errors='coerce');d['kw']=pd.to_numeric(d.kw,errors='coerce')
    rows=len(d);neg=int((d.kw<0).sum());dup=int(d.t.duplicated().sum())
    d=d.dropna(subset=['t']).drop_duplicates('t');d.loc[d.kw<0,'kw']=np.nan
    g=d.set_index('t').kw.resample('h');h=pd.DataFrame({'kwh':g.mean(),'n':g.count()}).reset_index()
    h['house']=int(re.search(r'House(\d+)',f,re.I)[1]);h['city']=re.split(r'[_/\\]',os.path.basename(f))[0].lower()
    return h,dict(house=h.house[0],city=h.city[0],rows=rows,neg=neg,dup=dup,start=str(d.t.min())[:10],end=str(d.t.max())[:10],cover=round(float((h.n>=30).mean()),3),annual=round(float(h.kwh.sum())))
if __name__=='__main__':
    fs=[f for f in glob.glob(sys.argv[1]+'/**/*.csv',recursive=True) if re.search(r'house\d+',f,re.I)]
    with ProcessPoolExecutor(6) as p: r=list(p.map(one,fs))
    pd.concat([x[0] for x in r]).to_pickle(sys.argv[2]);q=pd.DataFrame([x[1] for x in r]).sort_values('house');q.to_csv(sys.argv[3],index=False);print(q.to_string())
