"""01/12/2026 — trades d'alertes (depuis le 20/10) par séance de marché, heure d'entrée à Paris.
Séances : Asie 00h-09h · Londres/Europe 09h-ouverture US (Londres, Francfort et Paris ouvrent tous à 9h Paris) ·
Europe + US = ouverture US (9h30 New York) à 17h30 Paris · US seul = 17h30-23h.
Résultat : P&L du message ; sinon, sortie au temps relevée sur les prix (fiable/sorties_temps_jeremy.csv,
points_releve puis points de Jeremy), à 2 micros (MNQ 4 $/pt, MES 10 $/pt, −5 $) ; sinon inconnu.
N'écrit aucun texte de message (le journal contient un jeton en clair).     python3 -I fiable/sessions_alertes.py"""
import csv, glob, re, collections, os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ICI = os.path.dirname(os.path.abspath(__file__))
PAR, NY = ZoneInfo("Europe/Paris"), ZoneInfo("America/New_York")
os.chdir(os.path.expanduser("~/ERGON/KAIROS-data"))
rows = {}
for f in glob.glob("**/TradingView_Alerts_Log*.csv", recursive=True) + ["Dim15nov/Alerts_data.csv"]:
    for x in csv.DictReader(open(f, encoding="utf-8-sig")):
        if "Ticker" not in x:
            break
        rows[(x["ID de l'alerte"], x["Heure"], x["Description"])] = x
R = sorted([x for x in rows.values() if x["Ticker"].startswith("CME_MINI:M")], key=lambda x: x["Heure"])


def pnl(d):
    m = re.search(r"P&L ≈? ?(-?[\d.,   ]+)\s*\$", d)
    return float(re.sub(r"[,   ]", "", m.group(1))) if m else None


T, ouv = [], {}
for x in R:
    d, k, tk = x["Description"], x["ID de l'alerte"], x["Ticker"].split(":")[1]
    if "au marché maintenant" in d:
        if k in ouv:
            ouv[k]["res"] = "sans sortie"
        ouv[k] = dict(tk=tk, t=x["Heure"], res=None, pnl=None)
        T.append(ouv[k])
    elif ("trade terminé" in d or "FERMER" in d) and k in ouv:
        o = ouv.pop(k)
        o["pnl"] = pnl(d)
        o["res"] = "objectif" if "OBJECTIF" in d else "stop" if "STOP" in d else "temps"
for o in ouv.values():
    o["res"] = "sans sortie"
T = [o for o in T if o["t"] >= "2026-10-20"]

# sorties au temps connues par les prix
REL = {}
for x in csv.DictReader(open(os.path.join(ICI, "sorties_temps_jeremy.csv"))):
    pts = x["points_releve"] if x["points_releve"] not in ("", "n/a") else x["points"]
    REL[(x["flux"].split()[0], x["flux"].split()[1], x["jour"], x["entree_paris"])] = float(pts)


def seance(tp):
    h = tp.hour * 60 + tp.minute
    us = tp.astimezone(NY).replace(hour=9, minute=30).astimezone(PAR)
    us = us.hour * 60 + us.minute
    return "Asie" if h < 9 * 60 else "Londres/Europe" if h < us else "Europe + US" if h < 17 * 60 + 30 else "US seul"


for o in T:
    tp = datetime.strptime(o["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).astimezone(PAR)
    o["seance"] = seance(tp)
    o["uni"] = o["tk"].split(", ")[1]
    o["ins"] = o["tk"][:3]
    if o["res"] == "temps" and o["pnl"] is None:
        p = REL.get((o["ins"], o["uni"], tp.strftime("%Y-%m-%d"), tp.strftime("%H:%M")))
        if p is not None:
            o["pnl"] = p * (4 if o["ins"] == "MNQ" else 10) - 5

SEANCES = ["Asie", "Londres/Europe", "Europe + US", "US seul"]


def ligne(nom, L):
    n = len(L)
    if not n:
        return f"{nom:<22}   0"
    g = sum((o["pnl"] or 0) > 0 or (o["pnl"] is None and o["res"] == "objectif") for o in L)
    p = sum((o["pnl"] is not None and o["pnl"] <= 0) or (o["pnl"] is None and o["res"] == "stop") for o in L)
    inc = n - g - p
    usd = sum(o["pnl"] for o in L if o["pnl"] is not None)
    tx = f"{g / (g + p):4.0%}" if g + p else "  — "
    return f"{nom:<22}{n:>4} | gagnants {g:>3} | perdants {p:>3} | inconnus {inc:>2} | réussite {tx} | P&L connu {usd:>+7.0f} $"


for uni in ("15m", "5m", "2m", None):
    print(f"\n== {uni or 'toutes unités'}")
    for s in SEANCES:
        L = [o for o in T if o["seance"] == s and (uni is None or o["uni"] == uni)]
        print(ligne(s, L))
        if uni:
            for ins in ("MNQ", "MES"):
                print("   " + ligne(ins, [o for o in L if o["ins"] == ins]))
