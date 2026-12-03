"""03/12 — JOURNAL : trades manuels de Jeremy × indicateurs du Relevé complet 15 min (HYPOTHESES.md, commit 3fc7b2a).

Lit l'export Tradezella sur place (jamais copié) ; n'écrit que des agrégats par caractéristique.

    uv run --with pandas --with openpyxl python journal.py
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI]
from decision56 import charger56  # noqa: E402

SYM = {"US500": "MES", "US100": "MNQ"}
DEB, COUPE, FINJ = pd.Timestamp("2026-01-05"), pd.Timestamp("2026-08-01"), pd.Timestamp("2026-11-14")
N_PERM, N_TESTS, G = 10000, 12, 0.025
CARAC = ["D1", "D4", "K4", "S56", "FORT", "CLX", "VR", "PIV", "HA15", "HEURE", "JOUR", "ETIRE"]


def positions():
    f = glob.glob(os.path.expanduser("~/ERGON/KAIROS-data/25k*/trades_*.csv"))[0]
    D = pd.read_csv(f, encoding="utf-8-sig")
    D = D[D.Symbol.isin(SYM)].copy()
    D["to"] = pd.to_datetime(D["Open Date"] + " " + D["Open Time"].str[:8])
    D["tc"] = pd.to_datetime(D["Close Date"] + " " + D["Close Time"].str[:8])
    D["d"] = np.where(D.Side == "long", 1, -1)
    D = D[(D.to >= DEB) & (D.to < FINJ)].sort_values(["Symbol", "d", "to"]).reset_index(drop=True)
    nouv = (D.Symbol != D.Symbol.shift()) | (D.d != D.d.shift()) | (D.to - D.to.shift() > pd.Timedelta(minutes=10))
    D["pos"] = nouv.cumsum()
    P = D.groupby("pos").agg(sym=("Symbol", "first"), d=("d", "first"), to=("to", "first"), tc=("tc", "max"),
                             pnl=("Net P&L", "sum"), lignes=("Net P&L", "size")).reset_index(drop=True)
    return P.sort_values("to").reset_index(drop=True), len(D)


def etats(P):
    out = []
    for sym, ins in SYM.items():
        X = P[P.sym == sym]
        if X.empty:
            continue
        B = charger56(ins, 15)
        fin_b = (B.t + pd.Timedelta(minutes=15)).values
        i = np.searchsorted(fin_b, X.to.values, side="right") - 1
        d = X.d.values
        trou = (X.to.values - fin_b[i]) > np.timedelta64(60, "m")
        sens = lambda v: np.where(d > 0, v > 0, v <= 0)
        b1, b4, k4 = B.b1.values[i], B.b4.values[i], B.k4.values[i]
        gL, gS = B.gob_L.values, B.gob_S.values
        s56 = np.array([(gL if s > 0 else gS)[max(k - 3, 0):k + 1].any() for k, s in zip(i, d)])
        cL, cS = B.clx_L.values, B.clx_S.values
        clx = np.array([(cL if s > 0 else cS)[max(k - 7, 0):k + 1].any() for k, s in zip(i, d)])
        e1 = B.e1.values[i]
        out.append(pd.DataFrame({
            "D1": sens(b1), "D4": sens(b4), "K4": sens(k4), "S56": s56,
            "FORT": np.where(d > 0, (b1 >= G) & (b4 >= G), (b1 <= -G) & (b4 <= -G)),
            "CLX": clx, "VR": B.vr.values[i] >= 1, "PIV": np.abs(B.pW.values[i]) < 1,
            "HA15": np.where(d > 0, B.ha_up.values[i] == 1, B.ha_up.values[i] == 0),
            "HEURE": X.to.dt.hour.values < 16, "JOUR": X.to.dt.day_of_week.isin([0, 4]).values,
            "ETIRE": np.where(d > 0, e1 > 0.6, e1 < -0.6), "trou": trou}, index=X.index))
    return pd.concat(out).sort_index()


def ecarts(g, pnl, f, m):
    """Écart de taux de gagnantes et de P&L moyen (présente − absente) sur le masque m."""
    a, b = m & f, m & ~f
    if a.sum() == 0 or b.sum() == 0:
        return np.nan, np.nan
    return g[a].mean() - g[b].mean(), pnl[a].mean() - pnl[b].mean()


def main():
    P, n_lignes = positions()
    E = etats(P)
    P = P.join(E)
    print(f"Lignes US500 / US100 utilisables : {n_lignes} ; positions : {len(P)} ;"
          f" entrées à plus d'1 h de la dernière bougie close (pause de séance) : {int(P.trou.sum())}")
    g, pnl = (P.pnl > 0).values, P.pnl.values
    h = {1: (P.to < COUPE).values, 2: (P.to >= COUPE).values}
    for k in (1, 2):
        print(f"  H{k} : {h[k].sum()} positions, {g[h[k]].sum()} gagnantes, P&L {pnl[h[k]].sum():+,.0f} $")
    rng = np.random.default_rng(5669)
    seuil = 0.05 / N_TESTS
    rows = []
    for c in CARAC:
        f = P[c].values.astype(bool)
        ligne = dict(caracteristique=c)
        for k in (1, 2):
            for nom, msk in (("present", f), ("absent", ~f)):
                m = h[k] & msk
                ligne |= {f"H{k}_{nom}_pos": int(m.sum()), f"H{k}_{nom}_gagn": int(g[m].sum()),
                          f"H{k}_{nom}_perd": int((pnl[m] < 0).sum()), f"H{k}_{nom}_pnl": float(pnl[m].sum())}
        (t1, p1), (t2, p2) = ecarts(g, pnl, f, h[1]), ecarts(g, pnl, f, h[2])
        obs = t1 + t2
        perm = np.empty(N_PERM)
        gg = g.astype(float)
        for z in range(N_PERM):
            s = 0.0
            for k in (1, 2):
                idx = np.flatnonzero(h[k])
                gp = gg.copy()
                gp[idx] = rng.permutation(gg[idx])
                s += ecarts(gp, pnl, f, h[k])[0]
            perm[z] = s
        p = (int((np.abs(perm) >= abs(obs) - 1e-12).sum()) + 1) / (N_PERM + 1) if np.isfinite(obs) else np.nan
        mini = min(ligne[f"H{k}_{n}_pos"] for k in (1, 2) for n in ("present", "absent"))
        cand = bool(np.isfinite(obs) and np.sign(t1) == np.sign(t2) != 0 and np.sign(p1) == np.sign(p2) == np.sign(t1)
                    and mini >= 5 and p < seuil)
        ligne |= dict(ecart_taux_H1=t1, ecart_taux_H2=t2, ecart_pnl_moyen_H1=p1, ecart_pnl_moyen_H2=p2, p=p, candidat=cand)
        rows.append(ligne)
        tx = lambda k, n: f"{ligne[f'H{k}_{n}_gagn']}/{ligne[f'H{k}_{n}_pos']} {ligne[f'H{k}_{n}_pnl']:+,.0f} $"
        print(f"  {c:5s} H1 présente {tx(1, 'present'):>16s} absente {tx(1, 'absent'):>16s} | H2 présente {tx(2, 'present'):>16s}"
              f" absente {tx(2, 'absent'):>16s} | écart taux {t1:+.0%} / {t2:+.0%}, P&L moyen {p1:+.0f} / {p2:+.0f} $ | p {p:.4f}"
              f" {'CANDIDAT' if cand else ''}", flush=True)
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(ICI, "journal_resultats.csv"), index=False)
    print(f"Candidats : {int(R.candidat.sum())} sur {N_TESTS} (seuil {seuil:.4f})")
    # descriptif mars-avril contre mai-13/11
    ma = ((P.to >= "2026-03-01") & (P.to < "2026-05-01")).values
    mn = (P.to >= "2026-05-01").values
    print(f"\nDescriptif : mars-avril {ma.sum()} positions ({g[ma].sum()} gagnantes, {pnl[ma].sum():+,.0f} $),"
          f" mai-13/11 {mn.sum()} positions ({g[mn].sum()} gagnantes, {pnl[mn].sum():+,.0f} $)")
    dur = (P.tc - P.to).dt.total_seconds() / 3600
    print(f"  durée médiane : mars-avril {dur[ma].median():.1f} h, mai-13/11 {dur[mn].median():.1f} h ;"
          f" positions par mois : {ma.sum() / 2:.1f} contre {mn.sum() / 6.45:.1f} ; lignes par position {P.lignes[ma].mean():.2f} contre {P.lignes[mn].mean():.2f}")
    print(f"  longs : {np.mean(P.d.values[ma] > 0):.0%} contre {np.mean(P.d.values[mn] > 0):.0%}")
    for c in CARAC:
        f = P[c].values.astype(bool)
        print(f"  {c:5s} présente : mars-avril {f[ma].mean():.0%}, mai-13/11 {f[mn].mean():.0%}")


if __name__ == "__main__":
    main()
