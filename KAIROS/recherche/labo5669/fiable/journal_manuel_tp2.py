"""03/12/2026 — trades manuels US500 : après TP1 (1R), le prix va-t-il à TP2 (2R) ou revient-il au BE ?
Chemin des prix = MES 15 min (charger56), base = (o+c)/2 de la bougie d'entrée − prix CFD. R = Trade Risk / quantité.
Horizon 32 bougies (8 h). Ne recopie aucune note.   python3 -I fiable/journal_manuel_tp2.py"""
import csv, glob, os, sys, collections
import pandas as pd, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "complet")]
from decision56 import charger56
B = charger56("MES", 15)[["t", "o", "h", "l", "c"]].reset_index(drop=True)
T = B.t.values
B["atr"] = (B.h - B.l).rolling(14).mean()
B["ema"] = B.c.ewm(span=50).mean()
r = list(csv.DictReader(open(glob.glob(os.path.expanduser("~/ERGON/KAIROS-data/25k*/trades_*.csv"))[0], encoding="utf-8-sig")))
f = lambda x: float(x) if x not in ("", None) else None
H = 32
# positions : lignes du même jour, même sens, ouvertes à moins de 5 min d'écart (TP1 / TP2 en lignes séparées)
L = []
for x in r:
    if x["Symbol"] != "US500" or not f(x["Quantity"]): continue
    L.append(dict(x=x, to=pd.Timestamp(x["Open Date"] + " " + x["Open Time"][:8])))
L.sort(key=lambda z: z["to"])
P = []
for z in L:
    if P and P[-1][0]["x"]["Side"] == z["x"]["Side"] and (z["to"] - P[-1][0]["to"]).total_seconds() <= 300: P[-1].append(z)
    else: P.append([z])
Rs = [abs(f(z["x"]["Trade Risk"])) / f(z["x"]["Quantity"]) for g in P for z in g if f(z["x"]["Trade Risk"])]
Rmed = float(np.median(Rs)); print("R médian connu", round(Rmed, 1), "pts ; R remplacé par la médiane quand le stop a été déplacé au BE (Trade Risk = 0)")
# tendance 1h / 4h sur bougies CLOSES : clôture vs EMA20
def tendance(regle):
    g = B.set_index("t").c.resample(regle, offset="0h" if regle == "1h" else "0h").last().dropna()
    return (g > g.ewm(span=20).mean()).astype(int) * 2 - 1
T1, T4 = tendance("1h"), tendance("4h")
def lire(S, t, regle):
    k = S.index.searchsorted(t.floor(regle), side="left") - 1  # dernière bougie close
    return int(S.iloc[k]) if k >= 0 else 0
out = []
for g in P:
    x = g[0]["x"]; to = g[0]["to"]
    if to < B.t.min() or to > B.t.max(): continue
    sd = 1 if x["Side"] == "long" else -1
    rk = [abs(f(z["x"]["Trade Risk"])) / f(z["x"]["Quantity"]) for z in g if f(z["x"]["Trade Risk"])]
    R = max(rk) if rk else Rmed
    i0 = np.searchsorted(T, np.datetime64(to), side="right") - 1
    E = (B.o[i0] + B.c[i0]) / 2
    st, k1, res = "", None, None
    for j in range(i0, min(i0 + H, len(B))):
        fav, adv = ((B.h[j] - E, E - B.l[j]) if sd > 0 else (E - B.l[j], B.h[j] - E))
        if st == "":
            if adv >= R: res = "stop avant TP1"; break
            if fav >= R: st, k1 = "tp1", j - i0
            if fav >= 2 * R: res = "TP1 puis TP2"; break
        else:
            if adv >= 0: res = "TP1 puis BE"; break
            if fav >= 2 * R: res = "TP1 puis TP2"; break
    if res is None: res = "TP1 puis rien (8 h)" if st else "rien (8 h)"
    hp = to.hour + to.minute / 60
    al = (lire(T1, to, "1h") == sd) + (lire(T4, to, "4h") == sd)
    out.append(dict(d=x["Open Date"], sd="long" if sd > 0 else "short", res=res, k1=k1, R=R, h=hp, al=al,
                    pnl=sum(f(z["x"]["Net P&L"]) for z in g), atrR=B.atr[i0] / R, ext=sd * (E - B.ema[i0]) / B.atr[i0]))
c = collections.Counter(o["res"] for o in out)
print("positions US500 testées", len(out), dict(c))
tp1 = [o for o in out if o["res"].startswith("TP1")]
def tab(nom, cle):
    print(f"\n-- {nom}")
    g = collections.defaultdict(list)
    for o in tp1: g[cle(o)].append(o)
    for k in sorted(g):
        L = g[k]; n2 = sum(o["res"] == "TP1 puis TP2" for o in L); nb = sum(o["res"] == "TP1 puis BE" for o in L)
        print(f"{str(k):<28} n={len(L):>3}  TP2 {n2:>2}  BE {nb:>2}  autre {len(L)-n2-nb}")
tab("bougies 15 min pour atteindre TP1", lambda o: "0 (même bougie)" if o["k1"] == 0 else "1-2 bougies" if o["k1"] <= 2 else "3+ bougies")
tab("heure d'entrée (Paris)", lambda o: "avant 15h30" if o["h"] < 15.5 else "15h30-16h30" if o["h"] < 16.5 else "après 16h30")
tab("sens", lambda o: o["sd"])
tab("1h et 4h (clôture vs EMA20) dans le sens", lambda o: ["aucun","un des deux","les deux"][o["al"]])
tab("période", lambda o: "jan-avr" if o["d"] < "2026-05" else "mai-déc")
tab("stop vs volatilité (ATR14 / R)", lambda o: "stop large (ATR<0.5R)" if o["atrR"] < 0.5 else "stop moyen" if o["atrR"] < 1 else "stop serré (ATR>1R)")
tab("étirement vs EMA50 dans le sens", lambda o: "contre / proche (<0.5 ATR)" if o["ext"] < 0.5 else "étiré 0.5-2 ATR" if o["ext"] < 2 else "très étiré >2 ATR")
