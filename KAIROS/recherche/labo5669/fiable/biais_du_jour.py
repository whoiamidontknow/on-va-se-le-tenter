"""03/12/2026 — quels repères disponibles à l'ouverture US annoncent le sens de la séance ?
Données MES / MNQ 15 min (charger56), heure de Paris convertie en heure de New York.
Cibles : 9h30→12h NY (15h30→18h Paris) et 10h30→12h NY (16h30→18h Paris).
Taux = part des jours où la cible va dans le sens du repère ; z = écart au hasard (50 %).
uv run --no-project --with pandas --with numpy --with openpyxl python biais_du_jour.py"""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "complet")]
import pandas as pd, numpy as np
from decision56 import charger56
for ins in ("MES", "MNQ"):
    B = charger56(ins, 15)[["t", "o", "h", "l", "c"]].copy()
    B["ny"] = B.t.dt.tz_localize("Europe/Paris", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("America/New_York")
    B = B.dropna(subset=["ny"]).set_index("ny")
    c = B.c
    h1 = c.resample("1h").last().dropna(); h4 = c.resample("4h", offset="2h").last().dropna()
    e1 = h1.ewm(span=20).mean(); e4 = h4.ewm(span=20).mean()
    rows = []
    for day, g in B.groupby(B.index.date):
        def px(hh, mm, col="o"):
            x = g[(g.index.hour == hh) & (g.index.minute == mm)]
            return float(x[col].iloc[0]) if len(x) else None
        o930, o1030, o1200 = px(9, 30), px(10, 30), px(12, 0)
        if None in (o930, o1030, o1200): continue
        t930 = g.index[(g.index.hour == 9) & (g.index.minute == 30)][0]
        nuit = g[g.index < t930]
        if len(nuit) < 20: continue
        o_nuit = float(nuit.o.iloc[0])  # 1re bougie du jour calendaire NY (≈ 6h Paris)
        prev = B[B.index < t930.normalize()]
        if not len(prev): continue
        clo_veille = float(prev.c.iloc[-1])
        k1 = h1.index.searchsorted(t930 - pd.Timedelta("1h"), side="right") - 1; k4 = h4.index.searchsorted(t930 - pd.Timedelta("4h"), side="right") - 1  # bougie CLOSE avant 9h30 (étiquette = début)
        if k1 < 20 or k4 < 20: continue
        sg = lambda v: 1 if v > 0 else -1 if v < 0 else 0
        rows.append(dict(
            jour=day,
            cible_1530=sg(o1200 - o930), cible_1630=sg(o1200 - o1030),
            matin=sg(o930 - o_nuit), veille=sg(o930 - clo_veille),
            tend_1h=sg(h1.iloc[k1] - e1.iloc[k1]), tend_4h=sg(h4.iloc[k4] - e4.iloc[k4]),
            premiere_heure=sg(o1030 - o930)))
    r = pd.DataFrame(rows)
    r["1h_et_4h"] = np.where(r.tend_1h == r.tend_4h, r.tend_1h, 0)
    print(f"\n== {ins} : {len(r)} jours ({r.jour.min()} → {r.jour.max()})")
    print(f"{'repère':<34}{'cible 15h30→18h':>20}{'cible 16h30→18h':>20}")
    for rep, nom in [("matin", "sens de la nuit/matin (→15h30)"), ("veille", "sens depuis la clôture veille"),
                     ("tend_1h", "tendance 1h (EMA20)"), ("tend_4h", "tendance 4h (EMA20)"), ("1h_et_4h", "1h ET 4h d'accord"),
                     ("premiere_heure", "sens 15h30→16h30")]:
        out = []
        for cib in ("cible_1530", "cible_1630"):
            if rep == "premiere_heure" and cib == "cible_1530": out.append(f"{'—':>20}"); continue
            x = r[(r[rep] != 0) & (r[cib] != 0)]
            p = (x[rep] == x[cib]).mean(); n = len(x); z = (p - .5) / np.sqrt(.25 / n)
            out.append(f"{p:>8.0%} n={n:<4} z={z:+.1f}")
        print(f"{nom:<34}" + "".join(f"{o:>20}" for o in out))
