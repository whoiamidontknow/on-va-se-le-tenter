"""02/12 — F15 : Dashator 15 min dans le sens du 56 (HYPOTHESES.md, commits e8e05d8 et 0c47b2c, extension 5 min).

F15k = bit da15m (dernière bougie 15 min terminée) ; F15b = bougie 15 min en cours reconstituée comme f_fiForming de
Strat5669_FIABLE ; F15kf = F15k et |corps / ATR| de la bougie terminée > médiane des décisions du 56 de H1.

    uv run --with pandas --with openpyxl python f15.py valider    # reconstruction contre b1 et da15m exportés
    uv run --with pandas --with openpyxl python f15.py mesurer 5
"""
import os
import sys

import numpy as np
import pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(ICI, "..", "complet")]
from decision56 import charger56  # noqa: E402
from objectifs import prep, FIN  # noqa: E402
from seuils import DEBUT, MILIEU  # noqa: E402
from moteur import issues, sequence, mesures  # noqa: E402

N_TIR, N_TESTS, NB = 2000, 12, 16


def utc(t):
    """Heures de Paris naïves (triées) -> UTC naïf (l'heure doublée d'octobre se lève par l'ordre)."""
    return t.dt.tz_localize("Europe/Paris", ambiguous="infer").dt.tz_convert("UTC").dt.tz_localize(None)


def ha_unite(R):
    """R : vraies bougies de l'unité (o h l c, triées) -> HA open, HA close, ATR 14 (RMA du vrai range HA)."""
    o, h, l, c = (R[x].values for x in "ohlc")
    hc = (o + h + l + c) / 4
    ho = np.empty(len(R))
    ho[0] = (o[0] + c[0]) / 2
    for k in range(1, len(R)):
        ho[k] = (ho[k - 1] + hc[k - 1]) / 2
    hh, hl = np.maximum.reduce([h, ho, hc]), np.minimum.reduce([l, ho, hc])
    pc = np.r_[np.nan, hc[:-1]]
    tr = np.where(np.isnan(pc), hh - hl, np.maximum.reduce([hh - hl, np.abs(hh - pc), np.abs(hl - pc)]))
    at = np.full(len(R), np.nan)
    if len(R) >= 14:
        at[13] = tr[:14].mean()
        for k in range(14, len(R)):
            at[k] = (at[k - 1] * 13 + tr[k]) / 14
    return pd.DataFrame({"ho": ho, "hc": hc, "atr": at}, index=R.index)


def reconstruire(B5, R, minutes):
    """Pour chaque bougie du graphique (B5, vrais prix) : bougie supérieure en cours reconstituée (corps, ATR, comme
    f_fiForming) et dernière bougie supérieure terminée (corps, ATR, comme ds_k / da). R : vraies bougies supérieures
    indexées par leur ouverture UTC. Rend un DataFrame aligné sur B5."""
    tu = utc(B5.t)
    blk = tu.dt.floor(f"{minutes}min")
    H = ha_unite(R)
    pos = R.index.get_indexer(blk)                        # bougie supérieure en cours
    ok = pos >= 0
    g = blk.values
    fo = B5.groupby(g).o.transform("first").values
    fh = B5.groupby(g).h.cummax().values
    fl = B5.groupby(g).l.cummin().values
    ho = np.where(ok, H.ho.values[pos], np.nan)
    hcp = np.where(ok & (pos > 0), H.hc.values[np.maximum(pos - 1, 0)], np.nan)
    atp = np.where(ok & (pos > 0), H.atr.values[np.maximum(pos - 1, 0)], np.nan)
    hcn = (fo + fh + fl + B5.c.values) / 4
    hh, hl = np.maximum.reduce([fh, ho, hcn]), np.minimum.reduce([fl, ho, hcn])
    trg = np.where(np.isnan(hcp), hh - hl, np.maximum.reduce([hh - hl, np.abs(hh - hcp), np.abs(hl - hcp)]))
    b_corps, b_atr = hcn - ho, (atp * 13 + trg) / 14
    # terminée : la bougie supérieure qui finit à la clôture de la bougie du graphique, sinon la précédente
    pas = B5.attrs.get("unite", 5)
    fin = ((tu + pd.Timedelta(minutes=pas)).dt.floor(f"{minutes}min") != blk).values
    kp = np.where(fin, pos, pos - 1)
    okk = ok & (kp >= 0)
    kpp = np.maximum(kp, 0)
    k_corps = np.where(okk, H.hc.values[kpp] - H.ho.values[kpp], np.nan)
    k_atr = np.where(okk, H.atr.values[kpp], np.nan)
    return pd.DataFrame({"b_corps": b_corps, "b_atr": b_atr, "k_corps": k_corps, "k_atr": k_atr}, index=B5.index)


def superieures(B5, minutes, source=None):
    """Vraies bougies supérieures : source (relevé de cette unité) si donnée, sinon agrégées depuis B5."""
    if source is not None:
        R = source[["o", "h", "l", "c"]].copy()
        R.index = utc(source.t)
        return R
    tu = utc(B5.t)
    g = tu.dt.floor(f"{minutes}min").values
    R = B5.groupby(g).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    return R


def valider():
    for ins in ("MNQ", "MES"):
        B5 = charger56(ins, 5)
        B15 = charger56(ins, 15)
        print(f"{ins} : 5 min {B5.t.min()} → {B5.t.max()} ({len(B5)}), 15 min {B15.t.min()} → {B15.t.max()} ({len(B15)})")
        X1 = reconstruire(B5, superieures(B5, 60), 60)
        X15 = reconstruire(B5, superieures(B5, 15, B15), 15)
        X15a = reconstruire(B5, superieures(B5, 15), 15)
        m = ((B5.t >= DEBUT) & (B5.t < FIN)).values
        b1 = B5.b1.values
        v1 = X1.b_corps.values / X1.b_atr.values
        ok = m & np.isfinite(b1) & np.isfinite(v1)
        s1 = np.mean(np.sign(np.where(b1[ok] > 0, 1, -1)) == np.where(v1[ok] > 0, 1, -1))
        print(f"  b1 exporté contre reconstruction 1 h : signes identiques {s1:.4%} sur {ok.sum()} bougies ;"
              f" écart absolu médian {np.median(np.abs(b1[ok] - v1[ok])):.5f}, 99e centile {np.quantile(np.abs(b1[ok] - v1[ok]), 0.99):.4f}")
        for nom, X in (("15 min du relevé 15 min", X15), ("15 min agrégé du 5 min", X15a)):
            k = X.k_corps.values
            okk = m & np.isfinite(k)
            sk = np.mean((B5.da15m.values[okk] == 1) == (k[okk] > 0))
            print(f"  da15m exporté contre bougie 15 min terminée ({nom}) : {sk:.4%} sur {okk.sum()} bougies")
        d = np.isfinite(X15.b_corps.values) & np.isfinite(X15a.b_corps.values) & m
        print(f"  F15b : relevé 15 min contre agrégé, signes identiques {np.mean((X15.b_corps.values[d] > 0) == (X15a.b_corps.values[d] > 0)):.4%}")


def ligne(pn):
    r = mesures(pn, 2)
    p2 = np.asarray(pn) * 2
    return dict(trades=r["n"], gagnants=int((p2 > 0).sum()), perdants=int((p2 < 0).sum()), pnl=r["pnl"], creux=r["baisse_max"])


def mesurer(u):
    u = int(u)
    seuil = 0.05 / N_TESTS
    rows = []
    for ins in ("MNQ", "MES"):
        B = prep(ins, u)
        X = reconstruire(B, superieures(B, 15, charger56(ins, 15)), 15)
        assert np.mean((B.da15m.values == 1) == (X.k_corps.values > 0)) > 0.999
        I = issues(B, 3.0, 0.6667, NB)
        t = B.t
        per = ((t >= DEBUT) & (t < FIN)).values
        moit = {1: per & (t < MILIEU).values, 2: per & (t >= MILIEU).values}
        L, S = B.gob_L.values == 1, B.gob_S.values == 1
        kc, bc = X.k_corps.values, X.b_corps.values
        force = np.abs(kc / X.k_atr.values)
        med = np.nanmedian(force[(L | S) & moit[1]])
        filtres = {"sans filtre": (np.ones(len(B), bool), np.ones(len(B), bool)),
                   "F15k": (kc > 0, kc <= 0),
                   "F15b": (bc > 0, bc <= 0),
                   "F15kf": ((kc > 0) & (force > med), (kc <= 0) & (force > med))}
        print(f"\n{ins} {u} min — médiane |corps / ATR| 15 min terminée sur H1 : {med:.4f}", flush=True)
        rng = np.random.default_rng(5669)
        for h in (1, 2):
            idx0 = np.flatnonzero((L | S) & moit[h])
            s0 = np.where(L[idx0], 1, -1)
            p0, ss0, pn0 = sequence(I, idx0, s0)
            base = ligne(pn0)
            for nom, (fL, fS) in filtres.items():
                garde = np.where(s0 > 0, fL[idx0], fS[idx0]) & (np.isfinite(kc[idx0]) if nom != "sans filtre" else True)
                pris, ss, pn = sequence(I, idx0[garde], s0[garde])
                r = ligne(pn)
                ev = dict()
                if nom != "sans filtre":
                    retire = ~np.isin(p0, idx0[garde])
                    perd, gagn = pn0 < 0, pn0 > 0
                    ev = dict(pertes_evitees=f"{int((retire & perd).sum())}/{int(perd.sum())}",
                              pertes_evitees_usd=float(-2 * pn0[retire & perd].sum()),
                              gains_perdus=f"{int((retire & gagn).sum())}/{int(gagn.sum())}",
                              gains_perdus_usd=float(2 * pn0[retire & gagn].sum()))
                    k = int(garde.sum())
                    tir = np.empty(N_TIR)
                    for z in range(N_TIR):
                        sel = np.sort(rng.choice(len(idx0), k, replace=False))
                        tir[z] = sequence(I, idx0[sel], s0[sel])[2].sum() * 2
                    ev["p_retrait"] = (int((tir >= r["pnl"]).sum()) + 1) / (N_TIR + 1)
                    ev["decisions_retirees"] = f"{len(idx0) - k}/{len(idx0)}"
                rows.append(dict(instrument=ins, unite=u, moitie=f"H{h}", filtre=nom, **r, **ev))
                print(f"  H{h} {nom:11s} {r} {ev}", flush=True)
    D = pd.DataFrame(rows)
    for (ins, nom), g in D[D.filtre != "sans filtre"].groupby(["instrument", "filtre"]):
        b = D[(D.instrument == ins) & (D.filtre == "sans filtre")].set_index("moitie").pnl
        f = g.set_index("moitie")
        cand = (f.pnl["H1"] > b["H1"] and f.pnl["H2"] > b["H2"] and f.pnl["H2"] > 0 and f.p_retrait["H2"] < seuil)
        D.loc[g.index, "candidat"] = cand
        print(f"{ins} {nom} : {'CANDIDAT' if cand else 'non'}")
    D.to_csv(os.path.join(ICI, f"f15_resultats_{u}min.csv"), index=False)
    print(f"Candidats : {int(D.candidat.fillna(False).astype(bool).sum())} (seuil p {seuil:.4f})")


if __name__ == "__main__":
    {"valider": valider, "mesurer": mesurer}[sys.argv[1]](*sys.argv[2:])
