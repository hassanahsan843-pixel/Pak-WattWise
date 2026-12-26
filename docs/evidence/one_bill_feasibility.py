import sys,numpy as np,pandas as pd
R=np.random.default_rng(7);D=sys.argv[1]
h=pd.read_pickle(D+'/hourly.pkl');h=h[~h.city.str.contains('.csv',regex=False)].drop_duplicates(['house','t'])
h['m']=h.t.dt.to_period('M')
W=[]
for c in h.city.unique():
    w=pd.read_csv(f'{D}/weather/{c.capitalize()}.csv',usecols=[0,1]);w.columns=['t','T'];w['t']=pd.to_datetime(w.t,format='mixed',errors='coerce');w['T']=pd.to_numeric(w['T'],errors='coerce')
    d=w.dropna().set_index('t')['T'].resample('D').mean();W.append(pd.DataFrame({'cdd':(d-24).clip(lower=0),'hdd':(18-d).clip(lower=0)}).groupby(d.index.to_period('M')).mean().assign(city=c).reset_index(names='m'))
W=pd.concat(W)
g=h.groupby(['house','city','m']).agg(k=('kwh','mean'),n=('kwh','count')).reset_index()
g['hrs']=g.m.dt.days_in_month*24;g=g[(g.n/g.hrs>=.9)&(g.k>0.01)].copy();g['u']=g.k*g.hrs
g=g.merge(W,on=['city','m']).sort_values(['house','m'])
rows=[]
for hh,q in g.groupby('house'):
    q=q.reset_index(drop=True)
    for i in range(3,len(q)):
        p=q.iloc[max(0,i-12):i];c=q.iloc[i]
        w=np.exp(-((p.cdd-c.cdd)**2+(p.hdd-c.hdd)**2)/18);w/=w.sum()+1e-9
        rows.append(dict(house=hh,city=c.city,m=c.m,u=c.u,cdd=c.cdd,hdd=c.hdd,l1=np.log(p.u.iloc[-1]),l3=np.log(p.u.iloc[-3:].mean()),la=np.log(p.u.mean()),ls=np.log((w*p.u).sum()+1),mx=np.log(p.u.max()),mn=np.log(p.u.min()),d1=c.cdd-p.cdd.iloc[-1],dh1=c.hdd-p.hdd.iloc[-1],da=c.cdd-p.cdd.mean(),dha=c.hdd-p.hdd.mean(),nh=len(p)))
x=pd.DataFrame(rows);y=np.log(x.u);fold=x.house.map({k:i%10 for i,k in enumerate(sorted(x.house.unique()))}).to_numpy()
def oof(cols,base=None):
    o=np.zeros(len(x));b=0 if base is None else x[base]
    Z=x[cols].to_numpy(float);Z=np.c_[Z,Z**2];t0=(y-b).to_numpy()
    for f in range(10):
        a,t=fold!=f,fold==f;mu,sd=Z[a].mean(0),Z[a].std(0)+1e-9;A=(Z[a]-mu)/sd;ym=np.median(t0[a]);w=np.ones(a.sum())
        for _ in range(15):  # Huber-weighted ridge
            B=np.linalg.solve((A*w[:,None]).T@A+10*np.eye(A.shape[1]),(A*w[:,None]).T@(t0[a]-ym));e=t0[a]-ym-A@B;c=1.35*1.48*np.median(abs(e))+1e-9;w=np.minimum(1,c/(abs(e)+1e-9))
        o[t]=ym+(Z[t]-mu)/sd@B
    return y-(o+b)
S={'no_history':oof(['cdd','hdd']),'history_naive(last month)':y-x.l1}
x=x.assign(r1=x.l1-x.la,r3=x.l3-x.la,rs=x.ls-x.la,rx=x.mx-x.la,rn=x.mn-x.la)
S['history_model']=oof(['r1','r3','rs','rx','rn','cdd','hdd','d1','dh1','da','dha','nh'],'la')
print('houses',x.house.nunique(),'house-months',len(x),'median units',round(x.u.median()))
out=[];HH=x.house.unique();ix={k:np.flatnonzero(x.house==k) for k in HH}
def rate(hit):
    b=[np.mean(np.concatenate([hit[ix[k]] for k in R.choice(HH,len(HH))])) for _ in range(300)]
    return f"{hit.mean()*100:.0f}% [{np.percentile(b,2.5)*100:.0f}-{np.percentile(b,97.5)*100:.0f}]"
inj={'+25% units':lambda u:u*1.25,'+50% units':lambda u:u*1.5,'x2 units':lambda u:u*2,'x3 units':lambda u:u*3,'-50% units':lambda u:u*.5,'-80% units':lambda u:u*.2,'night +0.3kW all month (45kWh)':lambda u:u+45,'night +1kW, 10 nights (50kWh)':lambda u:u+50,'5 one-hour 3kW spikes (15kWh)':lambda u:u+15}
for n,r in S.items():
    r=r.to_numpy();hi,lo=np.quantile(r,.95),np.quantile(r,.05);q=dict(src=n,MdAPE=f"{np.median(np.abs(np.exp(-r)-1))*100:.0f}%")
    for k,f in inj.items():
        z=r+np.log(f(x.u)/x.u).to_numpy();q[k]=rate(z<lo if k[0]=='-' else z>hi)
    out.append(q)
# hourly evidence: same house-months, same 5% false-alarm rate
key=set(zip(x.house,x.m));N={};K={};sc={'base':[],'n3':[],'n10':[],'sp':[]};ks=[]
for hh,q in h.groupby('house'):
    s=q.set_index('t').kwh.asfreq('h');M=s.to_numpy()[: len(s)//24*24];off=s.index[0].hour;s=s.iloc[(24-off)%24:];s=s.iloc[:len(s)//24*24];A=s.to_numpy().reshape(-1,24);days=s.index[::24]
    for m in sorted(set(days.to_period('M'))):
        if (hh,m) not in key: continue
        i=np.flatnonzero(days.to_period('M')==m);a=i[0]
        if a<28: continue
        P,C=A[a-28:a],A[i]
        if np.isnan(P).mean()>.1: continue
        nP=np.nansum(P[:,:5],1);med=np.median(nP);mad=np.median(abs(nP-med))*1.48+.15
        pmax=np.nanmax(P,0);sd=np.nanstd(P,0)+.1
        def night(C): v=(np.nansum(C[:,:5],1)-med)/mad;return pd.Series(v).rolling(5).median().max()
        def spike(C): return np.sort(np.nan_to_num((C-pmax)/sd,nan=-9).ravel())[-5]
        c3=C.copy();c3[:,:5]+=.3;c1=C.copy();j=R.choice(len(C)-10);c1[j:j+10,:5]+=1
        cs=C.copy();f=cs.ravel();f[R.choice(f.size,5,replace=False)]+=3
        ks.append((night(C),night(c3),night(c1),spike(C),spike(cs)))
k=np.array(ks);tn,ts=np.nanquantile(k[:,0],.95),np.nanquantile(k[:,3],.95)
pd.set_option('display.width',250,'display.max_columns',30,'display.max_colwidth',40)
print(pd.DataFrame(out).set_index('src').T.to_string())
print('hourly n',len(k),'night all-month %.0f%%'%(100*np.mean(k[:,1]>tn)),'night 10 %.0f%%'%(100*np.mean(k[:,2]>tn)),'spikes %.0f%%'%(100*np.mean(k[:,4]>ts)))
