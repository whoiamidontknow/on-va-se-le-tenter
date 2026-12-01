"""01/12 — INDEX : stop et objectif indexés sur le contexte du trade (HYPOTHESES.md, commit 9361d03).

56 en lecture alertes (gob), une géométrie (stop ATR × objectif R) par tranche, apprise sur H1, mesurée sur H2 contre la
géométrie fixe 3 ATR / 0,6667 R et contre le hasard A / B / L (même règle indexée appliquée aux entrées tirées).

    uv run --with pandas --with openpyxl python indexe.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI, os.path.join(ICI, "..", "complet")]
from objectifs import prep, FIN  # noqa: E402
from seuils import DEBUT, MILIEU  # noqa: E402
from moteur import issues, sequence, mesures, hasard  # noqa: E402

KS, RS, NB, FIXE = (1.5, 2, 3, 4), (0.5, 0.6667, 1, 1.5, 2), 16, (3, 0.6667)
GRILLE = [(k, r) for k in KS for r in RS]
MIN_TR, N_TIR, G, N_TESTS = 60, 2000, 0.025, 16
PAR, NY = "Europe/Paris", "America/New_York"
SEANCES = ("Asie", "Londres/Europe", "Europe + US", "US seul")


def seance(te):
    """te : heures d'entrée (Paris, naïves) -> 0 Asie, 1 Londres/Europe, 2 Europe + US, 3 US seul."""
    jour = te.dt.normalize()
    us = (jour + pd.Timedelta(hours=9, minutes=30)).dt.tz_localize(NY).dt.tz_convert(PAR).dt.tz_localize(None)
    m = te.dt.hour * 60 + te.dt.minute
    mu = us.dt.hour * 60 + us.dt.minute
    return np.select([m < 540, m < mu, m < 17 * 60 + 30], [0, 1, 2], 3)


class Cas:
    def __init__(self, ins, u):
        B = prep(ins, u)
        self.B, self.ins, self.u, n = B, ins, u, len(B)
        t = B.t
        self.per = ((t >= DEBUT) & (t < FIN)).values
        self.h1 = self.per & (t < MILIEU).values
        self.h2 = self.per & (t >= MILIEU).values
        L, S = B.gob_L.values == 1, B.gob_S.values == 1
        self.idx = np.flatnonzero((L | S) & self.per)
        self.sens = np.where(L[self.idx], 1, -1)
        self.I = {g: issues(B, g[0], g[1], NB) for g in GRILLE}
        # tranches par bougie et par sens (-1 = pas de tranche -> géométrie fixe)
        vr = (B.atr / B.atr.rolling(96, min_periods=96).mean()).values
        i1 = self.idx[self.idx_h(1)]
        bornes = np.nanquantile(vr[i1], [1 / 3, 2 / 3])
        self.bornes_vr = bornes
        t1 = np.where(np.isfinite(vr), np.searchsorted(bornes, vr, side="right"), -1)
        te = t.shift(-1).fillna(t.iloc[-1])
        t2 = seance(te)
        b1, b4 = B.b1.values, B.b4.values
        g_L = ((b1 >= G) & (b4 >= G)).astype(int)
        g_S = ((b1 <= -G) & (b4 <= -G)).astype(int)
        self.tr = {"I1": (t1, t1, ("vr bas", "vr moyen", "vr haut")),
                   "I2": (t2, t2, SEANCES),
                   "I3": (g_L, g_S, ("56 seul", "GODLIKE")),
                   "I1xI2": (np.where(t1 >= 0, t1 * 4 + t2, -1),) * 2
                   + (tuple(f"{a} · {s}" for a in ("vr bas", "vr moyen", "vr haut") for s in SEANCES),)}

    def idx_h(self, h):
        m = self.h1 if h == 1 else self.h2
        return m[self.idx]

    def compose(self, nom, geo):
        """geo : dict tranche -> (k, R) ; tranches absentes -> FIXE. Rend un dict d'issues par bougie."""
        trL, trS, noms = self.tr[nom]
        out = {}
        for s, tr in (("L", trL), ("S", trS)):
            for c in ("p1", "r", "lib"):
                a = self.I[FIXE][f"{c}_{s}"].copy()
                for q, g in geo.items():
                    m = tr == q
                    a[m] = self.I[g][f"{c}_{s}"][m]
                out[f"{c}_{s}"] = a
        return out

    def seq(self, I, h):
        m = self.idx_h(h)
        return sequence(I, self.idx[m], self.sens[m])

    def tranche_de(self, nom, pris, ss):
        trL, trS, _ = self.tr[nom]
        return np.where(ss > 0, trL[pris], trS[pris])

    def apprendre(self, nom, h=1):
        """Une géométrie par tranche admise (≥ 60 trades sur la moitié h à géométrie fixe), chacune choisie seule."""
        If = self.compose(nom, {})
        pris, ss, _ = self.seq(If, h)
        nt = pd.Series(self.tranche_de(nom, pris, ss)).value_counts()
        geo, detail = {}, {}
        for q in range(len(self.tr[nom][2])):
            n = int(nt.get(q, 0))
            if n < MIN_TR:
                detail[q] = dict(n=n, geo=None)
                continue
            best, bp = None, -np.inf
            for g in GRILLE:
                p = self.seq(self.compose(nom, {q: g}), h)[2].sum()
                if p > bp + 1e-9:
                    best, bp = g, p
            geo[q] = best
            detail[q] = dict(n=n, geo=best)
        return geo, detail


def ligne(pn):
    r = mesures(pn, 2)
    p2 = np.asarray(pn) * 2
    return dict(trades=r["n"], gagnants=int((p2 > 0).sum()), perdants=int((p2 < 0).sum()), pnl=r["pnl"], creux=r["baisse_max"])


def main():
    rows, geos = [], {}
    seuil = 0.05 / N_TESTS
    for u in (15, 5):
        for ins in ("MNQ", "MES"):
            C = Cas(ins, u)
            If = C.compose("I1", {})
            fixe = {h: ligne(C.seq(If, h)[2]) for h in (1, 2)}
            print(f"\n{ins} {u} min — 56 alertes, géométrie fixe 3 / 0,6667 : H1 {fixe[1]} | H2 {fixe[2]}"
                  f" ; terciles vr H1 {C.bornes_vr.round(3)}", flush=True)
            for nom in ("I1", "I2", "I3", "I1xI2"):
                geo, det = C.apprendre(nom, 1)
                geo2, _ = C.apprendre(nom, 2)          # descriptif seulement : ce que H2 aurait choisi
                Ix = C.compose(nom, geo)
                res = {h: ligne(C.seq(Ix, h)[2]) for h in (1, 2)}
                m2 = C.idx_h(2)
                p = {}
                for ref in ("A", "B", "L"):
                    tir = hasard(C.B, Ix, C.h2, C.idx[m2], C.sens[m2], n_tir=N_TIR, ref=ref)
                    p[ref] = (int((tir.pnl >= res[2]["pnl"]).sum()) + 1) / (N_TIR + 1)
                cand = (res[1]["pnl"] > 0 and res[2]["pnl"] > 0 and res[2]["pnl"] > fixe[2]["pnl"]
                        and max(p.values()) < seuil)
                noms = C.tr[nom][2]
                gt = lambda g: "fixe" if g is None else f"{g[0]}/{g[1]}"
                gtxt = " ; ".join(f"{noms[q]} ({d['n']} tr) {gt(d['geo'])}" for q, d in det.items())
                h2txt = " ; ".join(f"{noms[q]} {g[0]}/{g[1]}" for q, g in geo2.items())
                print(f"  {nom:6s} H1 {res[1]} | H2 {res[2]} | p_A {p['A']:.4f} p_B {p['B']:.4f} p_L {p['L']:.4f}"
                      f" | {'CANDIDAT' if cand else 'non'}\n         géométries H1 : {gtxt}\n         (H2 aurait choisi : {h2txt})",
                      flush=True)
                for h in (1, 2):
                    rows.append(dict(instrument=ins, unite=u, indexation=nom, moitie=f"H{h}", regle="fixe", **fixe[h]))
                    rows.append(dict(instrument=ins, unite=u, indexation=nom, moitie=f"H{h}", regle="indexée", **res[h],
                                     **({f"p_{k}": v for k, v in p.items()} if h == 2 else {}),
                                     candidat=cand if h == 2 else None))
                geos[f"{ins}_{u}_{nom}"] = {noms[q]: dict(trades_H1=d["n"], geo=None if d["geo"] is None else list(d["geo"]),
                                                          geo_si_H2=list(geo2[q]) if q in geo2 else None)
                                            for q, d in det.items()}
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(ICI, "indexe_resultats.csv"), index=False)
    json.dump(geos, open(os.path.join(ICI, "indexe_geometries.json"), "w"), ensure_ascii=False, indent=1)
    print(f"\nCandidats : {int(D.candidat.fillna(False).astype(bool).sum())} sur {N_TESTS} (seuil p {seuil:.4f})")


if __name__ == "__main__":
    main()
