"""05/12/2026 — rituel du samedi : alertes Strat5669 (flux classique) contre trades du graphique.
1. Complète les sorties au temps sans P&L dans le message par le P&L du trade du graphique
   qui entre à la même minute (heure de Paris), même instrument, même unité (2 micros).
   Contrôle : sur les trades objectif / stop, le graphique doit donner le même résultat.
2. Fantômes dans les deux sens, sur la période où le flux d'alertes existait :
   alerte sans trade au graphique / trade au graphique sans alerte.
3. Table gagnants / perdants par indice × unité.
Exports graphique : KAIROS-data/alertes/<mois>/<jour>/graphique/<unité>/Strat5669_(alertes)_*.xlsx
N'écrit aucun texte de message (le journal contient un jeton en clair).
    uv run --offline --no-project --with pandas --with openpyxl python -I fiable/rituel_graphique.py [dossier_graphique]"""
import glob, os, re, sys, warnings
import pandas as pd
from zoneinfo import ZoneInfo

warnings.filterwarnings("ignore")
os.chdir(os.path.expanduser("~/ERGON/KAIROS-data"))
GD = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("alertes/*/*/graphique"))[-1]
DEBUT = "2026-10-20"

L = [pd.read_csv(f, encoding="utf-8-sig") for f in glob.glob("**/TradingView_Alerts_Log*.csv", recursive=True) + ["Dim15nov/Alerts_data.csv"]]
d = pd.concat([x for x in L if "Ticker" in x]).drop_duplicates(["ID de l'alerte", "Heure", "Description"])
d = d[d.Ticker.str.startswith("CME_MINI:M")].sort_values("Heure")


def flux(s):
    m = re.match(r"\s*\[(F15 [kb])\]", s)
    return m.group(1) if m else "classique"


T, ouv = [], {}
for _, x in d.iterrows():
    s = x.Description
    k = (x["ID de l'alerte"], flux(s))
    if "au marché maintenant" in s:
        if k in ouv:
            ouv[k]["res"] = "sans sortie"
        ouv[k] = dict(t=x.Heure, tk=x.Ticker.split(":")[1], flux=k[1], res="sans sortie", pnl=None)
        T.append(ouv[k])
    elif ("trade terminé" in s or "FERMER" in s) and k in ouv:
        o = ouv.pop(k)
        m = re.search(r"P&L ≈? ?(-?[\d.,   ]+)\s*\$", s)
        o["pnl"] = float(re.sub(r"[,   ]", "", m.group(1))) if m else None
        o["res"] = "objectif" if "OBJECTIF" in s else "stop" if "STOP" in s else "temps"
T = pd.DataFrame(T)
T = T[(T.t >= DEBUT) & (T.flux == "classique")].copy()
T["tp"] = pd.to_datetime(T.t).dt.tz_convert(ZoneInfo("Europe/Paris")).dt.tz_localize(None).dt.floor("min")
T["ins"] = T.tk.str[:3]
T["u"] = T.tk.str.split(", ").str[1]

G, DEB = {}, {}
for f in glob.glob(f"{GD}/*/*.xlsx"):
    u, ins = f.split("/")[-2], ("MES" if "MES1" in f else "MNQ")
    g = pd.read_excel(f, "Trades")
    g["t"] = pd.to_datetime(g["Date et heure"])
    e = g[g.Type.str.startswith("Entrer")].set_index("Numéro de trade")
    s = g[g.Type.str.startswith("Sortir")].set_index("Numéro de trade")
    for n, r in e.iterrows():
        G[(ins, u, r.t)] = (s.loc[n, "Signal"], float(r["P&L net USD"]), r.t)
    DEB[(ins, u)] = g.t.min()
    DEB[("fin", ins, u)] = g.t.max()

T["g"] = [G.get((a, b, c)) for a, b, c in zip(T.ins, T.u, T.tp)]
T = T[[(a, b) in DEB and c >= DEB[(a, b)] and c <= DEB[("fin", a, b)] for a, b, c in zip(T.ins, T.u, T.tp)]]

k = T[T.g.notna() & T.res.isin(["objectif", "stop"])]
ok = sum((r.res == "objectif") == (r.g[1] > 0) for r in k.itertuples())
print(f"Graphique : {GD}")
print(f"Contrôle objectif/stop, même résultat au graphique : {ok}/{len(k)}")

rempli = T.pnl.isna() & T.g.notna()
T.loc[rempli, "pnl"] = [r[1] for r in T.loc[rempli, "g"]]
print(f"Sorties sans P&L complétées par le graphique : {rempli.sum()} ; restent inconnues : {(T.pnl.isna() & ~T.res.isin(['objectif', 'stop'])).sum()}")

T["G"] = (T.res == "objectif") | (T.res.isin(["temps", "sans sortie"]) & (T.pnl > 0))
T["P"] = (T.res == "stop") | (T.res.isin(["temps", "sans sortie"]) & (T.pnl <= 0))
print("\n== Alertes (flux classique), depuis le", DEBUT)
for (ins, u), x in T.groupby(["ins", "u"]):
    g, p = int(x.G.sum()), int(x.P.sum())
    usd = x.pnl.sum()
    print(f"{ins} {u:>3} | trades {len(x):>3} | gagnants {g:>3} | perdants {p:>3} | inconnus {len(x) - g - p:>2} | réussite {g / (g + p):4.0%} | P&L connu {usd:>+7.0f} $")

print("\n== Fantômes (sur la période où le flux d'alertes existait)")
for (ins, u), x in T.groupby(["ins", "u"]):
    a0, a1 = x.tp.min(), x.tp.max()
    gr = [v for kk, v in G.items() if kk[0] == ins and kk[1] == u and a0 <= kk[2] <= a1]
    vus = set(x.tp)
    sans_alerte = [v for v in gr if v[2] not in vus]
    alerte_sans_graph = x[x.g.isna()]
    print(f"{ins} {u:>3} | alertes {len(x):>3} dont absentes du graphique {len(alerte_sans_graph):>2} | trades graphique {len(gr):>3} dont sans alerte {len(sans_alerte):>2}")

print("\n== Par jour de la semaine (heure de Paris de l'entrée), flux classique")
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
T["jour"] = T.tp.dt.dayofweek


def cellule(x):
    g, p = int(x.G.sum()), int(x.P.sum())
    return f"{g}/{g + p} {g / (g + p):4.0%} {x.pnl.sum():+6.0f}$" if g + p else "—"


lignes = [("tous", T)] + [(f"{u} seul", T[T.u == u]) for u in ("15m", "2m", "5m")] + [(f"{i} {u}", x) for (i, u), x in T.groupby(["ins", "u"])]
print(f"{'':10}" + "".join(f"{JOURS[j]:>20}" for j in sorted(T.jour.unique())))
for nom, x in lignes:
    print(f"{nom:10}" + "".join(f"{cellule(x[x.jour == j]):>20}" for j in sorted(T.jour.unique())))
print("(gagnants / trades avec résultat, taux, P&L connu à 2 micros)")
