"""06/12/2026 — F15 sur UN mois (Relevé complet 2/5/15 min du 05/11 au 04/12, KAIROS-data/fiable/mois-2026-11).
Descriptif, hors protocole (pas de H1/H2) : A) les 4 shorts MNQ 5 min du graphique sans alerte [F15] ; B) 2 min sans filtre / F15k / F15b
(lecture b, 3 ATR / 0,6667 R / 16 bougies, 2 contrats) ; C) contre retrait au hasard. Validation : la simulation retrouve 44/45 alertes MNQ 2 min et 41/41 MES.
    uv run --offline --no-project --with pandas --with numpy --with openpyxl python fiable/f15_mois.py"""
import os, sys, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
F=os.path.expanduser("~/ERGON/on-va-se-le-tenter/KAIROS/recherche/labo5669/fiable")
sys.path[:0]=[F,os.path.join(F,"..","complet"),os.path.expanduser("~/ERGON/on-va-se-le-tenter/KAIROS/dataset")]
from releve_complet import charger
from decision56 import complete56
from f15 import reconstruire, superieures
from moteur import issues, sequence
M=os.path.expanduser("~/ERGON/KAIROS-data/fiable/mois-2026-11")
def ch(ins,u): return complete56(charger(ins,dossier=f"{M}/{u}min"))
# A) 4 shorts MNQ 5 min du graphique
B=ch("MNQ",5); R15=ch("MNQ",15)
X=reconstruire(B,superieures(B,15,R15),15)
print("contrôle da15m vs reconstruction k :",np.mean((B.da15m.values==1)==(X.k_corps.values>0)))
for e in ["2026-12-02 17:20","2026-12-03 08:05","2026-12-03 09:30","2026-12-04 03:10","2026-12-04 18:35"]:
    i=B.index[B.t==pd.Timestamp(e)-pd.Timedelta(minutes=5)]
    if len(i)==0: print(e,"bougie absente"); continue
    i=i[0]
    print(e,"| go b S/L",int(B.gob_S[i]),int(B.gob_L[i]),"| k corps",round(X.k_corps[i],2),"→","baissier" if X.k_corps[i]<=0 else "haussier","| b corps",round(X.b_corps[i],2),"→","baissier" if X.b_corps[i]<=0 else "haussier")
# B) 2 min sur le mois
for ins in ("MNQ","MES"):
    B=ch(ins,2); R15=ch(ins,15)
    X=reconstruire(B,superieures(B,15,R15),15)
    I=issues(B,3.0,0.6667,16)
    L,S=B.gob_L.values==1,B.gob_S.values==1
    idx0=np.flatnonzero(L|S); s0=np.where(L[idx0],1,-1)
    kc,bc=X.k_corps.values,X.b_corps.values
    print(f"\n{ins} 2 min {B.t.min():%d/%m} → {B.t.max():%d/%m}, contrôle da15m {np.mean((B.da15m.values==1)==(kc>0)):.4f}")
    for nom,(fL,fS) in {"sans filtre":(np.ones(len(B),bool),)*2,"F15k":(kc>0,kc<=0),"F15b":(bc>0,bc<=0)}.items():
        g=np.where(s0>0,fL[idx0],fS[idx0])
        p,ss,pn=sequence(I,idx0[g],s0[g]); pn=np.asarray(pn)*2
        print(f"  {nom:11s} trades {len(pn):3d} | gagnants {int((pn>0).sum()):3d} perdants {int((pn<0).sum()):3d} | P&L brut {pn.sum():+7.0f} $")
rng=np.random.default_rng(5669)
for ins in ("MNQ","MES"):
    B=ch(ins,2); R15=ch(ins,15); X=reconstruire(B,superieures(B,15,R15),15); I=issues(B,3.0,0.6667,16)
    L,S=B.gob_L.values==1,B.gob_S.values==1; idx0=np.flatnonzero(L|S); s0=np.where(L[idx0],1,-1)
    for nom,c in (("F15k",X.k_corps.values),("F15b",X.b_corps.values)):
        g=np.where(s0>0,c[idx0]>0,c[idx0]<=0); r=np.sum(sequence(I,idx0[g],s0[g])[2])*2
        k=int(g.sum()); T=[]
        for _ in range(2000):
            sel=np.sort(rng.choice(len(idx0),k,replace=False)); T.append(np.sum(sequence(I,idx0[sel],s0[sel])[2])*2)
        T=np.array(T); print(ins,nom,f"P&L {r:+.0f} $ | décisions gardées {k}/{len(idx0)} | retrait au hasard : médiane {np.median(T):+.0f} $, p = {(np.sum(T>=r)+1)/2001:.3f}")
