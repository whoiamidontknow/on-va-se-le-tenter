"""04/12 — DET-J (stop au Detector sur les trades manuels de Jeremy) et PIV-L (longs sur rejet de pivot), HYPOTHESES.md, 72b11e7.

Lit le journal Tradezella sur place (jamais copié) ; n'écrit que des agrégats.

    uv run --offline --no-project --with pandas --with numpy --with openpyxl python det_piv.py
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ICI]
from decision56 import charger56  # noqa: E402
from f15 import ha_unite  # noqa: E402

TICK, COMM, NB, N_TIR, N_TESTS = 0.25, 1.25, 32, 2000, 5
VP = {"MES": 5.0, "MNQ": 2.0}
SYM = {"US500": "MES", "US100": "MNQ"}
FROT = {"US500": 1.0, "US100": 1.75}
DEB, MIL, FIN = pd.Timestamp("2023-10-17"), pd.Timestamp("2025-05-01"), pd.Timestamp("2026-11-14")
PERIODES = [("avant 08/2025", "2000", "2025-08-01"), ("08-12/2025", "2025-08-01", "2026-01-01"),
            ("jan-avr 2026", "2026-01-01", "2026-05-01"), ("mai-13/11/2026", "2026-05-01", "2026-11-14")]


def prix(ins):
    B = charger56(ins, 15).reset_index(drop=True)
    H = ha_unite(B)
    B["detH"] = H.hc + B.detU * H.atr                       # bord proche de la zone d'offre au-dessus
    B["detB"] = H.hc - B.detD * H.atr                       # bord proche de la zone de demande au-dessous
    return B


def chemin(B, j0, d, E, S, sl):
    """Moitié TP1 1 R, moitié TP2 2 R, BE après TP1, bougies j0 … j0+NB−1. Rend les deux prix de sortie et la bougie de sortie."""
    o, h, l, c = B.o.values, B.h.values, B.l.values, B.c.values
    R = abs(E - S)
    tp = [E + d * R, E + 2 * d * R]
    out, st = [None, None], S
    j = j0
    fin = min(j0 + NB, len(B)) - 1
    while j <= fin:
        if (l[j] <= st) if d > 0 else (h[j] >= st):
            px = (min(o[j], st) if d > 0 else max(o[j], st)) - d * sl
            return [px if x is None else x for x in out], j
        tp1 = False
        for k in (0, 1):
            if out[k] is None and ((h[j] >= tp[k]) if d > 0 else (l[j] <= tp[k])):
                out[k] = max(o[j], tp[k]) if d > 0 else min(o[j], tp[k])
                tp1 |= k == 0
        if out[0] is not None and out[1] is not None:
            return out, j
        if tp1:
            st = E
        j += 1
    return [c[fin] - d * sl if x is None else x for x in out], fin


# ───────────────────────────── DET-J ─────────────────────────────
def positions():
    f = glob.glob(os.path.expanduser("~/ERGON/KAIROS-data/25k*/trades_20261203032354.csv"))[0]
    d = pd.read_csv(f, encoding="utf-8-sig")
    d["to"] = pd.to_datetime(d["Open Date"] + " " + d["Open Time"].str[:8])
    d = d.sort_values("to")
    P, cur = [], None
    for _, x in d.iterrows():                               # regroupement de journal_manuel_complet.py
        if cur and x.Side == cur[-1].Side and x.Symbol == cur[-1].Symbol and x["Account Name"] == cur[-1]["Account Name"] \
                and (x.to - cur[0].to).total_seconds() <= 300:
            cur.append(x)
        else:
            if cur:
                P.append(cur)
            cur = [x]
    P.append(cur)
    rows = []
    for p in P:
        if p[0].Symbol not in SYM:
            continue
        rk = [abs(x["Trade Risk"]) / x.Quantity for x in p if pd.notna(x["Trade Risk"]) and x["Trade Risk"] != 0 and x.Quantity]
        rows.append(dict(sym=p[0].Symbol, d=1 if p[0].Side == "long" else -1, to=p[0].to, R=max(rk) if rk else np.nan,
                         reel=sum(x["Net P&L"] for x in p)))
    P = pd.DataFrame(rows)
    for s in SYM:
        m = P.sym == s
        P.loc[m & P.R.isna(), "R"] = P.loc[m, "R"].median()
    return P[(P.to >= DEB) & (P.to < FIN)].reset_index(drop=True)


def r_pos(B, k, d, E, D, frot):
    x = chemin(B, k + 1, d, E, E - d * D, 0.0)[0]
    return 0.5 * ((x[0] - E) * d + (x[1] - E) * d) / D - frot / D


def det_j():
    P = positions()
    Bs = {ins: prix(ins) for ins in SYM.values()}
    lignes = []
    for s, ins in SYM.items():
        X = P[P.sym == s]
        B = Bs[ins]
        fin_b = (B.t + pd.Timedelta(minutes=15)).values
        for r in X.itertuples():
            k = np.searchsorted(fin_b, np.datetime64(r.to), side="right") - 1
            if k < 0 or (np.datetime64(r.to) - fin_b[k]) > np.timedelta64(60, "m"):
                continue
            E, atr = B.c.values[k], B.atr.values[k]
            niv = B.detH.values[k] + 2 * TICK if r.d < 0 else B.detB.values[k] - 2 * TICK
            D = (niv - E) * -r.d if np.isfinite(niv) else np.nan
            ok = bool(np.isfinite(D) and 0.3 * atr <= D <= 4 * atr)
            lignes.append(dict(sym=s, d=r.d, to=r.to, k=k, E=E, Rreel=r.R, D=D if ok else np.nan, ok=ok, frot=FROT[s],
                               r_reel=r_pos(B, k, r.d, E, r.R, FROT[s]), atr=atr, ins=ins))
    L = pd.DataFrame(lignes)
    L["per"] = ""
    for nom, a, b in PERIODES:
        L.loc[(L.to >= a) & (L.to < b), "per"] = nom
    U = L[L.ok].reset_index(drop=True)
    U["r_det"] = [r_pos(Bs[u.ins], u.k, u.d, u.E, u.D, u.frot) for u in U.itertuples()]
    med = U.D.median()
    U["r_fixe"] = [r_pos(Bs[u.ins], u.k, u.d, u.E, med, u.frot) for u in U.itertuples()]
    # hasard : permutations des distances Detector
    n = len(U)
    M = np.array([[r_pos(Bs[u.ins], u.k, u.d, u.E, Dq, u.frot) for Dq in U.D.values] for u in U.itertuples()])
    rng = np.random.default_rng(5669)
    tir = np.array([M[np.arange(n), rng.permutation(n)].sum() for _ in range(N_TIR)])
    obs = U.r_det.sum()
    p = (int((tir >= obs).sum()) + 1) / (N_TIR + 1)
    print(f"DET-J : {len(P)} positions US500/US100 dans la période, {len(L)} rejouables, {len(U)} avec stop Detector utilisable"
          f" (sans zone ou hors 0,3-4 ATR : {len(L) - len(U)})")
    print(f"  distance médiane : stop réel {U.Rreel.median():.1f} pts / {np.median(U.Rreel / U.atr):.2f} ATR ; Detector"
          f" {U.D.median():.1f} pts / {np.median(U.D / U.atr):.2f} ATR")
    print(f"  stop réel, toutes les positions rejouables : R {L.r_reel.sum():+.1f} ({len(L)}) ; P&L réel du journal sur ces positions"
          f" {P.reel.sum():+,.0f} $ (info)")
    rows = []
    gagne = 0
    for nom, a, b in PERIODES + [("total", "2000", "2027")]:
        m = (U.to >= a) & (U.to < b)
        g = U[m]
        e = dict(periode=nom, positions=int(m.sum()), R_reel=g.r_reel.sum(), R_detector=g.r_det.sum(), R_fixe_mediane=g.r_fixe.sum(),
                 usd_reel=100 * g.r_reel.sum(), usd_detector=100 * g.r_det.sum(),
                 gagnants_reel=int((g.r_reel > 0).sum()), gagnants_detector=int((g.r_det > 0).sum()))
        if nom != "total" and len(g) >= 5 and e["R_detector"] > e["R_reel"]:
            gagne += 1
        rows.append(e)
        print(f"  {nom:15s} n {e['positions']:3d} | stop réel R {e['R_reel']:+6.1f} ({e['usd_reel']:+7,.0f} $, {e['gagnants_reel']} gagnants)"
              f" | Detector R {e['R_detector']:+6.1f} ({e['usd_detector']:+7,.0f} $, {e['gagnants_detector']} gagnants)"
              f" | distance fixe médiane R {e['R_fixe_mediane']:+6.1f}")
    cand = bool(obs > U.r_reel.sum() and gagne >= 3 and p < 0.05 / N_TESTS)
    print(f"  hasard (permutations des distances) : médiane {np.median(tir):+.1f} R, p {p:.4f} ; périodes gagnées {gagne}/4"
          f" → {'CANDIDAT' if cand else 'non'}")
    for s in SYM:
        g = U[U.sym == s]
        print(f"  {s} : n {len(g)}, R réel {g.r_reel.sum():+.1f}, R Detector {g.r_det.sum():+.1f}")
    R = pd.DataFrame(rows)
    R["test"], R["p_hasard"], R["candidat"] = "DET-J", p, cand
    return R


# ───────────────────────────── PIV-L ─────────────────────────────
def pnl_long(B, i):
    """Long sur la bougie de signal i : entrée ouverture i+1 + 1 tick, stop Detector au-dessous. (P&L $, bougie de sortie) ou None."""
    if i + 1 >= len(B):
        return None
    E = B.o.values[i + 1] + TICK
    S = B.detB.values[i] - 2 * TICK
    D = E - S
    atr = B.atr.values[i]
    if not (np.isfinite(D) and np.isfinite(atr) and 0.3 * atr <= D <= 4 * atr):
        return None
    x, j = chemin(B, i + 1, 1, E, S, TICK)
    return ((x[0] - E) + (x[1] - E)) * VP[B.attrs["instrument"]] - 4 * COMM, j


def signaux(B):
    o, h, l, c, atr = B.o.values, B.h.values, B.l.values, B.c.values, B.atr.values
    niv = np.vstack([c - B[x].values * atr for x in ("pA", "pM", "pW")])
    rg = h - l
    meche = np.minimum(o, c) - l
    sig = np.zeros(len(B), int)                              # 1 annuel, 2 mensuel, 3 hebdo
    for q in (2, 1, 0):
        L = niv[q]
        ok = np.r_[False, c[:-1] > L[1:]] & (l <= L) & (c > L) & (rg > 0) & (meche >= 0.4 * rg) & np.isfinite(L)
        sig[ok] = q + 1
    return sig


def piv_l():
    rows = []
    for ins in ("MES", "MNQ"):
        B = prix(ins)
        t = B.t
        moit = {"H1": ((t >= DEB) & (t < MIL)).values, "H2": ((t >= MIL) & (t < FIN)).values}
        hm = (t.dt.hour * 60 + t.dt.minute).values
        sig = signaux(B)
        # P&L d'un long à chaque bougie (pour le hasard)
        tous = np.full(len(B), np.nan)
        sortie = np.zeros(len(B), int)
        for i in range(len(B)):
            v = pnl_long(B, i)
            if v is not None:
                tous[i], sortie[i] = v
        for nom, fen in (("PIV-L", np.ones(len(B), bool)), ("PIV-L-S", (hm >= 16 * 60 + 30) & (hm < 18 * 60))):
            pris, libre = [], -1
            for i in np.flatnonzero((sig > 0) & fen):
                if i <= libre or not np.isfinite(tous[i]):
                    continue
                pris.append(i)
                libre = sortie[i]                             # une position à la fois
            pris = np.array(pris, int)
            rng = np.random.default_rng(5669)
            for hn, m in moit.items():
                T = pris[m[pris]]
                pn = tous[T]
                cum = np.cumsum(pn)
                dd = float(np.max(np.maximum.accumulate(np.r_[0, cum])[1:] - cum)) if len(pn) else 0.0
                e = dict(test=f"{nom} {ins}", moitie=hn, trades=len(T), gagnants=int((pn > 0).sum()), perdants=int((pn < 0).sum()),
                         pnl=float(pn.sum()), creux=dd, annuel=int((sig[T] == 1).sum()), mensuel=int((sig[T] == 2).sum()),
                         hebdo=int((sig[T] == 3).sum()))
                if len(T):
                    pools = {}
                    cand_b = np.flatnonzero(m & np.isfinite(tous))
                    for x in np.unique(hm[T]):
                        pools[x] = cand_b[hm[cand_b] == x]
                    tir = np.empty(N_TIR)
                    for z in range(N_TIR):
                        tir[z] = sum(tous[rng.choice(pools[x])] for x in hm[T])
                    e["p_hasard"] = (int((tir >= e["pnl"]).sum()) + 1) / (N_TIR + 1)
                    e["hasard_median"] = float(np.median(tir))
                rows.append(e)
                print(f"{nom:8s} {ins} {hn} : {e['trades']:4d} trades ({e['annuel']} A / {e['mensuel']} M / {e['hebdo']} W),"
                      f" {e['gagnants']} gagnants, {e['perdants']} perdants, P&L {e['pnl']:+9,.0f} $, creux {dd:7,.0f} $"
                      + (f" | hasard médian {e['hasard_median']:+,.0f} $, p {e['p_hasard']:.4f}" if len(T) else ""), flush=True)
    R = pd.DataFrame(rows)
    for tst, g in R.groupby("test"):
        g = g.set_index("moitie")
        cand = bool(g.pnl["H1"] > 0 and g.pnl["H2"] > 0 and g.p_hasard.get("H2", 1) < 0.05 / N_TESTS)
        R.loc[R.test == tst, "candidat"] = cand
        print(f"{tst} : {'CANDIDAT' if cand else 'non'}")
    return R


if __name__ == "__main__":
    a = det_j()
    b = piv_l()
    pd.concat([a, b]).to_csv(os.path.join(ICI, "det_piv_resultats.csv"), index=False)
    print(f"Candidats : {int(a.candidat.iloc[0]) + int(b.drop_duplicates('test').candidat.sum())} sur {N_TESTS} (seuil {0.05 / N_TESTS:.3f})")
