"""03/12/2026 — compte rendu des alertes : par flux (indice × unité) et par variante (classique, [F15 k], [F15 b], [GA]),
depuis le 20/10 et sur la dernière période. N'écrit aucun texte de message (jeton dans le journal).
    python3 -I fiable/compte_rendu_alertes.py [AAAA-MM-JJ début de la dernière période]"""
import csv, glob, re, os, sys, collections
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
PAR = ZoneInfo("Europe/Paris")
ICI = os.path.dirname(os.path.abspath(__file__))
DEB = sys.argv[1] if len(sys.argv) > 1 else "2026-11-28"
os.chdir(os.path.expanduser("~/ERGON/KAIROS-data"))
rows = {}
for f in glob.glob("**/TradingView_Alerts_Log*.csv", recursive=True) + ["Dim15nov/Alerts_data.csv"]:
    for x in csv.DictReader(open(f, encoding="utf-8-sig")):
        if "Ticker" not in x: break
        rows[(x["ID de l'alerte"], x["Heure"], x["Description"])] = x
R = sorted([x for x in rows.values() if x["Ticker"].startswith("CME_MINI:M")], key=lambda x: x["Heure"])
def pnl(d):
    m = re.search(r"P&L ≈? ?(-?[\d.,   ]+)\s*\$", d)
    return float(re.sub(r"[,   ]", "", m.group(1))) if m else None
def var(d):
    v = " ".join(t for t in ("[F15 k]", "[F15 b]", "[GA]") if t in d)
    return v or "classique"
REL = {}
for x in csv.DictReader(open(os.path.join(ICI, "sorties_temps_jeremy.csv"))):
    p = x["points_releve"] if x["points_releve"] not in ("", "n/a") else x["points"]
    REL[(x["flux"], x["jour"], x["entree_paris"])] = float(p)
T, ouv = [], {}
for x in R:
    d, k, tk = x["Description"], x["ID de l'alerte"], x["Ticker"].split(":")[1]
    if "au marché maintenant" in d:
        if k in ouv: ouv[k]["res"] = "sans sortie"
        ouv[k] = dict(tk=tk, t=x["Heure"], var=var(d), etiq="GODLIKE" if "GODLIKE" in d else "56 seul", res=None, pnl=None,
                      rat="RATTRAPAGE" in d, rep="REPRISE" in d)
        T.append(ouv[k])
    elif ("trade terminé" in d or "FERMER" in d) and k in ouv:
        o = ouv.pop(k); o["pnl"] = pnl(d)
        o["res"] = "objectif" if "OBJECTIF" in d else "stop" if "STOP" in d else "temps"
for o in ouv.values(): o["res"] = "en cours"
T = [o for o in T if o["t"] >= "2026-10-20"]
for o in T:
    tp = datetime.strptime(o["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(PAR)
    o["tp"] = tp; o["ins"] = o["tk"][:3]; o["uni"] = o["tk"].split(", ")[1]
    if o["res"] == "temps" and o["pnl"] is None:
        p = REL.get((f"{o['ins']} {o['uni']}", tp.strftime("%Y-%m-%d"), tp.strftime("%H:%M")))
        if p is not None: o["pnl"] = p * (4 if o["ins"] == "MNQ" else 10) - 5
def ligne(nom, L):
    n = len(L)
    if not n: return
    w = sum(o["res"] == "objectif" for o in L); l = sum(o["res"] == "stop" for o in L)
    tp = [o for o in L if o["res"] == "temps"]
    tpp = sum((o["pnl"] or 0) > 0 for o in tp); tpn = sum(o["pnl"] is not None and o["pnl"] <= 0 for o in tp)
    enc = sum(o["res"] in ("en cours", "sans sortie") for o in L)
    g, p = w + tpp, l + tpn
    usd = sum(o["pnl"] for o in L if o["pnl"] is not None)
    inc = len(tp) - tpp - tpn
    print(f"{nom:<26}{n:>4} | gagnants {g:>3} | perdants {p:>3} | réussite {g/(g+p) if g+p else 0:4.0%} | obj {w:>2} stop {l:>2} temps {len(tp):>2}"
          f"{f' (?{inc})' if inc else '':<6}| ouverts {enc} | P&L connu {usd:>+7.0f} $")
ORDRE = [f"{i}1!, {u}" for u in ("15m", "5m", "2m") for i in ("MNQ", "MES")]
for titre, L0 in ((f"DEPUIS LE 20/10", T), (f"DEPUIS LE {DEB[8:]}/{DEB[5:7]}", [o for o in T if o["tp"].strftime("%Y-%m-%d") >= DEB])):
    print(f"\n===== {titre}")
    for k in ORDRE:
        for v in sorted({o["var"] for o in L0 if o["tk"] == k}):
            ligne(f"{k} {v}", [o for o in L0 if o["tk"] == k and o["var"] == v])
    ligne("TOTAL", L0)
print(f"\n===== TRADES DEPUIS LE {DEB}")
for o in T:
    if o["tp"].strftime("%Y-%m-%d") >= DEB:
        print(f"{o['tk']:<14} {o['var']:<10} {o['tp']:%a %d/%m %H:%M} {o['etiq']:<8} {'RAT ' if o['rat'] else ''}{'REP ' if o['rep'] else ''}{o['res']:<9} {o['pnl'] if o['pnl'] is not None else '?'}")
