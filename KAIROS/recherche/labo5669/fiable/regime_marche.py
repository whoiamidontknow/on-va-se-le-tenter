"""04/12/2026 — marché « en range » vs « en tendance » : est-ce que ça change le résultat ?
Régime du jour = efficacité sur 10 séances (|C - C[-10]| / somme |ΔC| quotidiens), calculé la VEILLE (connu avant la séance).
Appliqué (1) aux trades manuels US500/US100 de Jeremy (export complet), (2) aux trades 15 min du relevé si dispo.
uv run --no-project --with pandas --with numpy --with openpyxl python regime_marche.py"""
import sys, os, glob
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "complet")]
import pandas as pd, numpy as np
from decision56 import charger56
def regime(ins):
    B = charger56(ins, 15)[["t", "c"]].set_index("t").c
    D = B.resample("1D").last().dropna()
    er = (D - D.shift(10)).abs() / D.diff().abs().rolling(10).sum()
    return er.shift(1)  # connu la veille
ER = {"US500": regime("MES"), "US100": regime("MNQ")}
f = max(glob.glob(os.path.expanduser("~/ERGON/KAIROS-data/25k*/trades_*.csv")), key=lambda p: len(open(p, encoding="utf-8-sig").readlines()))
d = pd.read_csv(f); d = d[d.Symbol.isin(["US500", "US100"])]
d["jour"] = pd.to_datetime(d["Open Date"])
d["er"] = [ER[s].get(j, np.nan) for s, j in zip(d.Symbol, d.jour)]
# positions par jour (somme P&L du jour) pour ne pas compter les lignes TP1/TP2 deux fois
j = d.dropna(subset=["er"]).groupby(["jour", "Symbol"]).agg(pnl=("Net P&L", "sum"), er=("er", "first")).reset_index()
q = j.er.quantile([1/3, 2/3]).values
j["regime"] = pd.cut(j.er, [-1, q[0], q[1], 2], labels=[f"range (ER<{q[0]:.2f})", "entre-deux", f"tendance (ER>{q[1]:.2f})"])
j["per"] = np.where(j.jour < "2026-05-01", "→ avril 2026", "mai-déc 2026")
print("jours de trading manuel avec régime connu :", len(j), "(données jusqu'au", max(s.index.max() for s in ER.values()).date(), ")")
print(j.groupby(["regime"], observed=True).pnl.agg(jours="count", total="sum", moyenne="mean", gagnants=lambda s: f"{(s>0).mean():.0%}").round(0).to_string())
print(j.groupby(["per", "regime"], observed=True).pnl.agg(jours="count", total="sum", gagnants=lambda s: f"{(s>0).mean():.0%}").round(0).to_string())
print("\nrégime récent (ER 10 séances) MNQ :", ER["US100"].dropna().tail(1).round(2).to_dict(), "| MES :", ER["US500"].dropna().tail(1).round(2).to_dict(), "| tiers :", q.round(2))
