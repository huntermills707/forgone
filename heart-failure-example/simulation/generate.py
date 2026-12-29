# Survival scenario drawn at random. Truth goes to truth.json, never printed.
# This example: python generate.py 7617351577035437583
import numpy as np,pandas as pd,json,secrets,sys
seed=int(sys.argv[1]) if len(sys.argv)>1 else secrets.randbits(64); q=np.random.default_rng(seed); S="./"
T=dict(seed=str(seed),n=int(q.choice([350,900,1800])),loghr_early=float(q.choice([0,-.4,-.8])),loghr_late=None,change_day=180,age_curve=float(q.choice([0,.5])),confounding=float(q.uniform(.3,.9)),kidney_nonprop=bool(q.random()<.4),missing_ef=float(q.choice([.03,.15])),ef_missing_if_sick=bool(q.random()<.5))
T["loghr_late"]=T["loghr_early"] if q.random()<.4 else float(q.choice([0,.3]))
n=T["n"]; age=q.normal(68,11,n).clip(30,95).round(); z=(age-68)/11; ef=q.normal(40,10,n).clip(12,70); w=(40-ef)/10; kid=(q.random(n)<1/(1+np.exp(1.2-.4*z)))*1; sex=q.random(n)<.42
tr=(q.random(n)<1/(1+np.exp(-(-.1+T["confounding"]*w-.3*z+.3*kid))))*1
lp=.45*z+T["age_curve"]*(z**2-1)*.6+.45*w+.1*sex; base=np.log(2)/1500
r1=base*np.exp(lp+T["loghr_early"]*tr+(1.1 if T["kidney_nonprop"] else .5)*kid); r2=base*np.exp(lp+T["loghr_late"]*tr+(.0 if T["kidney_nonprop"] else .5)*kid)
E=q.exponential(1,n); c=T["change_day"]; t=np.where(E<r1*c,E/r1,c+(E-r1*c)/r2)
start=pd.Timestamp("2019-01-01")+pd.to_timedelta(q.integers(0,1095,n),"D"); end=pd.Timestamp("2023-06-30"); adm=(end-start).days.to_numpy(); lost=q.exponential(6000,n); obs=np.ceil(np.minimum.reduce([t,adm,lost])).clip(1); died=(t<=np.minimum(adm,lost))*1
visits=q.poisson(obs/120*np.exp(.2*w)); last=start+pd.to_timedelta(obs,"D")
efm=ef.round(); pm=T["missing_ef"]*(np.exp(.7*w)/np.exp(.7*w).mean() if T["ef_missing_if_sick"] else 1); efm=np.where(q.random(n)<pm,np.nan,efm)
d=pd.DataFrame(dict(id=q.permutation(np.arange(20001,20001+n)),discharge_date=start.strftime("%Y-%m-%d"),drug=np.where(tr,"B","A"),age=age.astype(int),sex=np.where(sex,"F","M"),ejection_fraction=efm,kidney_disease=np.where(kid,"yes","no"),clinic_visits=visits,last_date=last.strftime("%Y-%m-%d"),status=np.where(died,"dead","alive")))
d.to_csv(S+"heart_failure.csv",index=False); json.dump(T,open(S+"truth.json","w")); print("written")
