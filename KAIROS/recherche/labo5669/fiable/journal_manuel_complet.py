"""03/12/2026 — tous les trades manuels de Jeremy (export Tradezella complet, 2024 → 2026).
Positions = lignes même compte, même symbole, même sens, ouvertes à ≤ 5 min. Avant / après Heikin Ashi (08/2025).
Ne recopie aucune note ni nom de compte.   uv run --no-project --with pandas python fiable/journal_manuel_complet.py"""
import pandas as pd, numpy as np, glob, os, sys
f = max(glob.glob(os.path.expanduser("~/ERGON/KAIROS-data/25k*/trades_*.csv")), key=lambda p: len(open(p, encoding="utf-8-sig").readlines()))
d = pd.read_csv(f)
if "--indices" in sys.argv: d = d[d.Symbol.isin(["US500", "US100"])]
d["to"] = pd.to_datetime(d["Open Date"] + " " + d["Open Time"].str[:8]); d["tc"] = pd.to_datetime(d["Close Date"] + " " + d["Close Time"].str[:8])
d = d.sort_values("to"); d["sd"] = d.Side.map({"long": 1, "short": -1}); d["pts"] = (d["Exit Price"] - d["Entry Price"]) * d.sd
acc = {a: f"compte {i+1}" for i, a in enumerate(d.drop_duplicates("Account Name")["Account Name"])}
d["cpt"] = d["Account Name"].map(acc)
P, cur = [], None
for _, x in d.iterrows():
    if cur and x.Side == cur[-1].Side and x.Symbol == cur[-1].Symbol and x.cpt == cur[-1].cpt and (x.to - cur[0].to).total_seconds() <= 300: cur.append(x)
    else:
        if cur: P.append(cur)
        cur = [x]
P.append(cur)
rows = []
for p in P:
    p2 = sorted(p, key=lambda x: x.tc); f0 = p2[0]
    pnl = sum(x["Net P&L"] for x in p)
    run = None
    if len(p) >= 2 and f0.pts > 0:
        run = pnl - f0["Net P&L"] / f0.Quantity * sum(x.Quantity for x in p)  # tout soldé au P&L unitaire de la 1re sortie
    rows.append(dict(t=p[0].to, sym=f0.Symbol, side=f0.Side, cpt=f0.cpt, n=len(p), pnl=pnl, run=run, h=p[0].to.hour + p[0].to.minute / 60,
                     dur=(p2[-1].tc - p[0].to).total_seconds() / 60))
r = pd.DataFrame(rows)
r["per"] = np.select([r.t < "2025-08-01", r.t < "2026-01-01", r.t < "2026-05-01"], ["1. avant HA (→ 07/2025)", "2. HA 08-12/2025", "3. jan-avr 2026"], "4. mai-déc 2026")
r["mois"] = r.t.dt.strftime("%Y-%m")
def st(L):
    w, l = L[L.pnl > 0.5], L[L.pnl < -0.5]
    nm = L.mois.nunique()
    return pd.Series(dict(positions=len(L), par_mois=round(len(L) / max(nm, 1), 1), gagnants=f"{len(w)/max(len(w)+len(l),1):.0%}",
                          gain_moy=round(w.pnl.mean(), 0) if len(w) else 0, perte_moy=round(l.pnl.mean(), 0) if len(l) else 0,
                          total=round(L.pnl.sum()), runner=round(L.run.dropna().sum())))
pd.set_option("display.width", 200)
print("fichier :", os.path.basename(f), "| lignes", len(d), "| positions", len(r), "| comptes", len(acc))
print("\n== par période"); print(r.groupby("per").apply(st).to_string())
print("\n== par compte"); print(r.groupby("cpt").apply(lambda L: pd.concat([pd.Series(dict(debut=L.t.min().strftime("%Y-%m"), fin=L.t.max().strftime("%Y-%m"))), st(L)])).to_string())
print("\n== par instrument"); print(r.groupby("sym").apply(st).sort_values("total").to_string())
r["heure"] = pd.cut(r.h, [-1, 9, 15.5, 16.5, 18, 25], labels=["<9h", "9h-15h30", "15h30-16h30", "16h30-18h", ">18h"])
for per in sorted(r.per.unique()):
    print(f"\n== heure d'entrée · {per}"); print(r[r.per == per].groupby("heure", observed=True).apply(st).to_string())
print("\n== sens par période"); print(r.groupby(["per", "side"]).apply(st).to_string())
g = r[r.run.notna()]
print("\n== moitié gardée (positions à TP1 gagnant puis reste)")
print(g.groupby("per").run.agg(n="count", total="sum", mediane="median", positifs=lambda s: (s > 5).sum(), negatifs=lambda s: (s < -5).sum()).round(0).to_string())
print("sans les 3 meilleurs par période :", {k: round(v.sort_values().iloc[:-3].sum()) for k, v in g.groupby("per").run})
print(g.groupby([g.per, g.heure], observed=True).run.agg(n="count", total="sum", positifs=lambda s: (s > 5).sum()).round(0).to_string())
print("\n== par mois"); print(r.groupby("mois").apply(lambda L: pd.Series(dict(n=len(L), total=round(L.pnl.sum()), runner=round(L.run.dropna().sum())))).T.to_string())
print("\n== par jour de la semaine (entrée)")
r["jour"] = r.t.dt.dayofweek.map(dict(enumerate(["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"])))
print(r.groupby("jour").apply(st).to_string())
print(r.groupby(["per", "jour"]).apply(st)[["positions", "gagnants", "total"]].to_string())
