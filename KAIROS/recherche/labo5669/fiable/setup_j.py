"""03/12 — SETUP_J : setup manuel de Jeremy codé par TALOS (HYPOTHESES.md, commit 61f0709), MES 15 min, vrais prix.

Hors échantillon 17/10/2023 → 31/12/2025 ; 2026 (→ 13/11) à part, pour le contrôle croisé avec l'export du Pine.

    uv run --with pandas --with openpyxl python setup_j.py            # mesures + hasard
    uv run --with pandas --with openpyxl python setup_j.py trades     # écrit setup_j_trades.csv (comptes Pine, toutes variantes)
"""
import os
import sys

import numpy as np
import pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI]
from decision56 import charger56  # noqa: E402
from f15 import utc  # noqa: E402

TICK, VP, COMM = 0.25, 5.0, 1.25
DEB, FIN_OOS, FIN = pd.Timestamp("2023-10-17"), pd.Timestamp("2026-01-01"), pd.Timestamp("2026-11-14")
N_TIR, N_TESTS = 2000, 5
VARIANTES = ["brut", "F1", "F2", "F3", "F4"]
INFO = "F1-F4"


def donnees():
    B = charger56("MES", 15).reset_index(drop=True)
    tu = utc(B.t)
    ny = tu.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    ch = tu.dt.tz_localize("UTC").dt.tz_convert("America/Chicago").dt.tz_localize(None)
    B["ny"], B["jour"], B["mn"] = ny, ny.dt.normalize(), ny.dt.hour * 60 + ny.dt.minute
    B["mm20"] = B.c.rolling(20).mean()
    sem = (ch + pd.Timedelta(hours=7)).dt.to_period("W-SUN")
    W = B.groupby(sem).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    P = ((W.h + W.l + W.c) / 3).shift(1)
    B["P"] = sem.map(P).values
    return B


def simuler(B, i, d, pine):
    """Trade entré à la clôture de la bougie i, sens d. Rend (P&L 2 contrats, indice de sortie)."""
    sl = 0.0 if pine else TICK
    c, h, l = B.c.values, B.h.values, B.l.values
    O = B.o.values
    jr, mn = B.jour.values, B.mn.values
    E = c[i] + d * sl
    S = h[i] + 2 * TICK if d < 0 else l[i] - 2 * TICK
    R = abs(c[i] - S)
    tp = [c[i] + d * R, c[i] + 2 * d * R]
    ouvert, sortie = [True, True], [None, None]
    st, j = S, i
    n = len(B)
    while j + 1 < n and jr[j + 1] == jr[i] and mn[j + 1] < 16 * 60:
        j += 1
        if (l[j] <= st) if d > 0 else (h[j] >= st):
            px = (min(O[j], st) if d > 0 else max(O[j], st)) - d * sl
            for k in (0, 1):
                if ouvert[k]:
                    sortie[k], ouvert[k] = px, False
            break
        tp1_maint = False
        for k in (0, 1):
            if ouvert[k] and ((h[j] >= tp[k]) if d > 0 else (l[j] <= tp[k])):
                sortie[k] = max(O[j], tp[k]) if d > 0 else min(O[j], tp[k])
                ouvert[k] = False
                tp1_maint |= k == 0
        if tp1_maint:
            st = E                                     # stop du reste à l'entrée, actif dès la bougie suivante
        if not any(ouvert):
            break
        if mn[j] == 15 * 60 + 45:
            break
    for k in (0, 1):                                   # sortie au marché : clôture de la bougie 15h45 (ou dernière du jour)
        if ouvert[k]:
            sortie[k] = c[j] - d * sl
    pnl = sum((sortie[k] - E) * d * VP for k in (0, 1)) - (0 if pine else 4 * COMM)
    return pnl, j


def signaux(B):
    """Par jour NY : liste des bougies de la fenêtre avec sens du signal (0 si aucun), O, HS, BS."""
    c, o, h, l, atr = B.c.values, B.o.values, B.h.values, B.l.values, B.atr.values
    rows = []
    for jr, g in B[(B.mn >= 570) & (B.mn <= 705)].groupby("jour"):
        if g.mn.iloc[0] != 570:
            continue
        O = o[g.index[0]]
        HS, BS = -np.inf, np.inf
        for i in g.index:
            HS, BS = max(HS, h[i]), min(BS, l[i])
            rg = h[i] - l[i]
            sig = 0
            if rg > 0 and np.isfinite(atr[i]):
                if HS - O >= atr[i] and (h[i] - max(o[i], c[i])) >= 0.4 * rg and c[i] < o[i]:
                    sig = -1
                elif O - BS >= atr[i] and (min(o[i], c[i]) - l[i]) >= 0.4 * rg and c[i] > o[i]:
                    sig = 1
            rows.append(dict(i=i, jour=jr, mn=B.mn.iloc[i], sig=sig, fade=-1 if HS - O >= O - BS else 1))
    return pd.DataFrame(rows)


def filtre(B, i, d, nom):
    k1, k4, ha, P, atr, mm = (B[x].values[i] for x in ("k1", "k4", "ha_up", "P", "atr", "mm20"))
    c = B.c.values[i]
    f = {"F1": (k1 > 0 and k4 > 0) if d > 0 else (k1 < 0 and k4 < 0),
         "F2": ha == 1 if d > 0 else ha == 0,
         "F3": bool(np.isfinite(P) and abs(c - P) < atr),
         "F4": (c - mm <= atr) if d > 0 else (c - mm >= -atr)}
    if nom == "brut":
        return True
    if nom == INFO:
        return all(f.values())
    return f[nom]


def trades(B, S, nom, pine):
    out = []
    for jr, g in S[S.sig != 0].groupby("jour"):
        for r in g.itertuples():
            if filtre(B, r.i, r.sig, nom):
                p, j = simuler(B, r.i, r.sig, pine)
                out.append(dict(jour=jr, mn=r.mn, d=r.sig, i=r.i, pnl=p, entree=B.c.values[r.i],
                                stop=B.h.values[r.i] + 2 * TICK if r.sig < 0 else B.l.values[r.i] - 2 * TICK))
                break
    return pd.DataFrame(out)


def ligne(T):
    p = T.pnl.values if len(T) else np.array([])
    cum = np.cumsum(p)
    dd = float(np.max(np.maximum.accumulate(np.r_[0, cum])[1:] - cum)) if len(p) else 0.0
    return dict(trades=len(p), gagnants=int((p > 0).sum()), perdants=int((p < 0).sum()), pnl=float(p.sum()), creux=dd)


def main():
    B = donnees()
    S = signaux(B)
    oos = (S.jour >= DEB) & (S.jour < FIN_OOS)
    # table des trades au hasard : chaque bougie de la fenêtre, chaque sens, compte réaliste
    W = S[oos].reset_index(drop=True)
    pl = {d: np.array([simuler(B, i, d, False)[0] for i in W.i]) for d in (1, -1)}
    jours = W.jour.unique()
    par_jour = {j: g for j, g in W.groupby("jour")}
    rng = np.random.default_rng(5669)
    seuil = 0.05 / N_TESTS
    rows = []
    for nom in VARIANTES + [INFO]:
        Tr = trades(B, S, nom, False)
        Tp = trades(B, S, nom, True)
        Tr, Tp = Tr[Tr.jour >= DEB], Tp[Tp.jour >= DEB]
        an = Tr.jour.dt.year
        res = {"oos": ligne(Tr[Tr.jour < FIN_OOS]), "2026": ligne(Tr[Tr.jour >= FIN_OOS])}
        for y in (2023, 2024, 2025):
            res[str(y)] = ligne(Tr[an == y])
        res["oos_pine"] = ligne(Tp[Tp.jour < FIN_OOS])
        To = Tr[Tr.jour < FIN_OOS]
        p = {}
        if len(To):
            n, ps, heures = len(To), (To.d < 0).mean(), To.mn.values
            for ref in ("A", "B"):
                tir = np.empty(N_TIR)
                for z in range(N_TIR):
                    s = 0.0
                    for jr in rng.choice(jours, n, replace=False):
                        g = par_jour[jr]
                        k = g.index[np.argmin(np.abs(g.mn.values - rng.choice(heures)))]
                        d = (-1 if rng.random() < ps else 1) if ref == "A" else W.fade.values[k]
                        s += pl[d][k]
                    tir[z] = s
                p[ref] = (int((tir >= res["oos"]["pnl"]).sum()) + 1) / (N_TIR + 1)
        cand = bool(nom != INFO and res["oos"]["pnl"] > 0 and res["2024"]["pnl"] > 0 and res["2025"]["pnl"] > 0
                    and p and max(p.values()) < seuil)
        print(f"\n{nom} (compte réaliste ; Pine sans frais hors échantillon : {res['oos_pine']['pnl']:+,.0f} $)"
              + (f" p_A {p['A']:.4f} p_B {p['B']:.4f}" if p else "") + f" {'CANDIDAT' if cand else ''}")
        for k in ("2023", "2024", "2025", "oos", "2026"):
            r = res[k]
            print(f"  {k:5s} {r['trades']:4d} trades, {r['gagnants']:3d} gagnants, {r['perdants']:3d} perdants, P&L {r['pnl']:+9,.0f} $, creux {r['creux']:7,.0f} $")
            rows.append(dict(variante=nom, periode=k, **r, **({f"p_{a}": v for a, v in p.items()} if k == "oos" else {}),
                             candidat=cand if k == "oos" else None))
    pd.DataFrame(rows).to_csv(os.path.join(ICI, "setup_j_resultats.csv"), index=False)
    print(f"\nCandidats : {sum(1 for r in rows if r.get('candidat'))} sur {N_TESTS} (seuil {seuil:.3f})")


def ecrire_trades():
    B = donnees()
    S = signaux(B)
    out = []
    for nom in VARIANTES + [INFO]:
        T = trades(B, S, nom, True)
        T["variante"] = nom
        T["entree_ny"] = B.ny.values[T.i] + pd.Timedelta(minutes=15)      # clôture de la bougie de rejet
        out.append(T.drop(columns=["i", "mn"]))
    pd.concat(out).to_csv(os.path.join(ICI, "setup_j_trades.csv"), index=False)


if __name__ == "__main__":
    ecrire_trades() if sys.argv[1:] == ["trades"] else main()
