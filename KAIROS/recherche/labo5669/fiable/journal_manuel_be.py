import csv,glob,os,sys,statistics as st
import pandas as pd, numpy as np
sys.path[:0]=[os.getcwd(), os.path.join(os.getcwd(),"..","complet")]
from decision56 import charger56
B=charger56("MES",15)[["t","o","h","l","c"]].reset_index(drop=True)
T=B.t.values
r=list(csv.DictReader(open(glob.glob(os.path.expanduser("~/ERGON/KAIROS-data/25k*/trades_*.csv"))[0],encoding="utf-8-sig")))
f=lambda x:float(x) if x not in ("",None) else None
out=[]
for x in r:
    if x["Symbol"]!="US500": continue
    q=f(x["Quantity"]); e=f(x["Entry Price"]); ex=f(x["Exit Price"]); pnl=f(x["Net P&L"]); sd=1 if x["Side"]=="long" else -1
    tgt=f(x["Initial Target"]); risk=f(x["Trade Risk"])
    to=pd.Timestamp(x["Open Date"]+" "+x["Open Time"][:8]); tc=pd.Timestamp(x["Close Date"]+" "+x["Close Time"][:8])
    if tc>B.t.max() or to<B.t.min(): continue
    i0=np.searchsorted(T,np.datetime64(to),side="right")-1; i1=np.searchsorted(T,np.datetime64(tc),side="right")-1
    if i0<0 or i1<0: continue
    # basis: MES - CFD, from entry bar range midpoint vs entry price ; use bar open-close mean
    basis=(B.o[i0]+B.c[i0])/2-e
    tp_pts=tgt/q if tgt and q else None
    sl_pts=abs(risk)/q if risk and q else None
    out.append(dict(d=x["Open Date"],sd=sd,e=e,ex=ex,pnl=pnl,q=q,tp=tp_pts,sl=sl_pts,i0=i0,i1=i1,basis=basis,res=(ex-e)*sd))
rr=[o["tp"]/o["sl"] for o in out if o["tp"] and o["sl"]]
med_rr=st.median(rr); print("US500 testables",len(out),"RR méd",round(med_rr,2),"basis méd",round(st.median(o['basis'] for o in out),1),"écart-type basis",round(np.std([o['basis'] for o in out]),1))
losses=[o for o in out if o["pnl"]<0]
mlpts=st.median([-o["res"] for o in losses])
def after(o,horizon=32):
    E=o["e"]+o["basis"]; sd=o["sd"]; tp=o["tp"]; sl=o["sl"] or tp/med_rr
    for j in range(o["i1"], min(o["i1"]+horizon, len(B))):
        h,l=B.h[j]-E, B.l[j]-E
        fav,adv=(h,-l) if sd>0 else (-l,h)
        if adv>=sl: return "stop d'origine"
        if fav>=tp: return "objectif"
    return "ni l'un ni l'autre (8 h)"
import collections
for nom,L in (("BE / quasi nuls",[o for o in out if abs(o["res"])<=0.2*mlpts]),("gagnants",[o for o in out if o["pnl"]>0 and abs(o["res"])>0.2*mlpts])):
    for per in (("jan-avr",lambda d:d<"2026-05"),("mai-nov",lambda d:d>="2026-05")):
        Ls=[o for o in L if per[1](o["d"]) and o["tp"]]
        c=collections.Counter(after(o) for o in Ls)
        gain=sum(o["tp"]*o["q"] for o in Ls if after(o)=="objectif"); perte=sum((o["sl"] or o["tp"]/med_rr)*o["q"] for o in Ls if after(o)=="stop d'origine")
        print(f"{nom:<16}{per[0]:<8} n={len(Ls):>3} {dict(c)}  si gardé jusqu'au bout : +{gain:.0f} $ objectifs / −{perte:.0f} $ stops (vs résultat réel {sum(o['pnl'] for o in Ls):+.0f} $)")
# winners: share that exited before target
w=[o for o in out if o["pnl"]>0 and o["tp"]]
print("gagnants sortis avant objectif:",sum(o["res"]<0.95*o["tp"] for o in w),"/",len(w))
