# Knee study. One site recorded the 12-week score upside down (100 - score). Site and effect are random; truth is not printed.
import numpy as np,pandas as pd,json,secrets,sys
seed=int(sys.argv[2]) if len(sys.argv)>2 else secrets.randbits(64); q=np.random.default_rng(seed)
eff=float(q.choice([4,6,8])); sites=list("ABCDEFGH"); bad=str(q.choice(sites)); rows=[]
for s in sites:
    m=110 if s==bad else int(q.integers(60,90)); u=q.normal(0,1.5); arm=q.permutation(np.arange(m)%2)
    b=q.normal(42,14,m).clip(2,95); age=q.normal(63,9,m).clip(40,88); y=50-eff/2+.62*(b-42)-.08*(age-63)+eff*arm+u+q.normal(0,10.5,m); y=(100-y if s==bad else y).clip(0,100)
    rows+=[(s,"program" if a else "usual",round(g),"FM"[int(q.random()<.45)],round(x),round(v)) for a,g,x,v in zip(arm,age,b,y)]
d=pd.DataFrame(rows,columns="site group age sex score_start score_12wk".split()).sample(frac=1,random_state=int(q.integers(1e6))); d.insert(0,"id",range(1,len(d)+1)); d.to_csv(sys.argv[1]+"/knee.csv",index=False)
r={s:np.corrcoef(g.score_start,g.score_12wk)[0,1] for s,g in d.groupby("site")}; assert r[bad]<-.4 and min(v for k,v in r.items() if k!=bad)>.4
json.dump(dict(seed=str(seed),effect=eff,reversed_site=bad,n=len(d)),open(sys.path[0]+"/knee.json","w")); print("written, trap present")
