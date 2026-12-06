# Labo 5669 — notes

## Améliorations du Relevé à demander à TALOS (via DAEMON, 19/11)
1. Écrire b1/b4 (et o1/o4, k1/k4) avec 5 décimales : 46 bougies par instrument ont 0.000 dans le
   commentaire, ce qui rend le signe (direction Dashator) inconnu et décale quelques trades en lecture b.
2. Ajouter l'ouverture de chaque bougie au parcours (o=16 valeurs) : les sorties « fin » se remplissent à
   l'ouverture de la bougie f+1, aujourd'hui estimée au milieu de la bougie quand elle est inconnue
   (34 à 37 trades sur 3 ans, écart cumulé de -465 à +136 $).

## Bougie non reproduite (étape 5)
Alerte MES du 02/11 00:45 (achat, sortie au temps) : aucune lecture ne la reproduit. Au recalcul, les
bougies de 00:15 et 00:30 ont com = 0 / fin = 1. Réouverture de séance au lendemain du passage des
États-Unis à l'heure d'hiver (01/11) : à vérifier dans le calcul de la fenêtre horaire en historique.

## Lecture k (dernière bougie terminée) non validée contre le testeur
Aucun export en préréglage 76 / 77 dans KAIROS-data. La lecture k applique à k1/k4 la règle qui
reproduit x2 à 99,97 % en lecture o ; un export Strat5669+ préréglage 77 (MNQ 15 min, 3 ans)
permettrait de la valider comme les lectures o et b.

## 20/11 — fantômes et volatilité (DAEMON, fantomes_vol.py)
Question de Jeremy : les trades fantômes sont-ils plus nombreux en période agitée (earnings, news) ?
2019-2024, scellé fermé. Fantôme = go56b sans go56 ; né après coup = go56 sans go56b.
- Taux de fantômes plat par quintile d'ATR relatif : MNQ 17-19 %, MES 16-21 %. 2020 (covid) = 2023.
- Nés après coup : plus fréquents au calme (Q1 : 50 % MNQ, 48 % MES).
- Résultat en lecture b par quintile : aucun quintile significativement positif (R entre -0,08 et +0,08, erreur ±0,045).
Conclusion : la volatilité ne prédit ni les fantômes ni le résultat. Le fantôme naît quand le Dashator 1 h / 4 h
est près de son seuil, pas quand le marché bouge fort. Limite : ATR, pas un calendrier d'annonces.

## 24/11 — range contre tendance (DAEMON, range_tendance.py)
Question de Jeremy (posée pour le 2 min ; faite en 15 min faute de bougies 2 min). 56 lu sur bougies 1 h / 4 h
terminées (go56k), 2019-2024, trades indépendants. Régimes : Directionnor graphique / 1 h / 4 h (avec, contre, range)
et ADX 15 min (<20, 20-25, >25). 12 découpes × 2 instruments × 2 périodes.
- Aucun régime positif et significatif sur les deux instruments et les deux périodes. Meilleure case : ADX 20-25,
  R positif dans les 4 cases (+0,07 / +0,07 MNQ, +0,13 / +0,01 MES) mais erreur ±0,08-0,13, P&L négatif sur 2 cases sur 4.
- MES : ADX > 25 nettement perdant en 2019-22 (−0,30 ± 0,13), pas en 2023-24.
- Fantômes : 16-20 % partout ; seule exception MES contre la tendance 4 h, 24 %.
Conclusion : range ou tendance ne sépare pas les bons trades du 56 sur 15 min. Non inscrit comme candidat.

## 25/11 — score de fiabilité de la couleur 1 h / 4 h (idée de Jeremy, score_fiabilite.py)
p_tf = P(couleur finale = couleur en cours | |corps| en quintiles, part écoulée en quarts), table 2019-22 ; score = p1 × p4.
- La table confirme l'intuition : 1 h quasi sûre dès |corps| > 0,4 ; 4 h fragile (petit corps : 58 % en début de bougie,
  78 % même en fin de bougie).
- Sur les trades pris en direct (go56b), fantômes par quart de score, contrôle 2023-24 : MNQ 39 % → 18 %, MES 41 % → 22 %
  (même ordre en construction). Le score divise les fantômes par deux, ne les supprime pas.
- Résultat : MES moitié haute positive en contrôle (+2 549 $, Q3 R +0,10 ± 0,07), MNQ moitié haute négative (−2 047 $).
  Aucun avantage établi ; à ne pas présenter comme un filtre gagnant.

## 25/11 — accord alertes / graphique par seuil de fiabilité (accord_seuil.py)
Décisions 2019-2024 (pas des trades : une position à la fois en réduit le nombre). Seuil 0 → 80 % :
alertes présentes sur le graphique MNQ 68 → 91 %, MES 69 → 86 % ; mais trades du graphique qui ont eu une alerte
MNQ 47 → 36 %, MES 50 → 37 % ; accord global 38-45 % au mieux (seuil 70 %) ; décisions par mois 17 → 1,6.
Le score protège des fantômes, pas des trades nés après coup. Accord 100 % = seulement la lecture bougies terminées.

## 25/11 — tableau des seuils 40 → 95 % (seuils_fiabilite.py), une position à la fois, 2 contrats
P&L des trades d'alerte 2019-2024 (construction + contrôle) : MNQ négatif jusqu'à 60 %, +137 à 70 %, +1 516 à 80 %,
+2 151 à 85 % (≈ 1 trade / mois) ; MES négatif partout sauf 65 % (+595), 85-95 % (+90 à +668, < 1 trade / mois).
Fantômes : 31-32 % sans filtre → ~21 % à 70 % → 10-15 % à 80 %. Le graphique avec la case cochée reste plus flatteur que
les alertes (ghosts perdants retirés) : à 80 %, MNQ +4 604 contre +1 516, MES +2 084 contre −416.
Meilleur compromis fiabilité : 80 %, mais aucun seuil ne gagne nettement sur les deux instruments et les deux périodes.

## 25/11 — seuils de fiabilité en 15 et 5 min, période de Jeremy (fiable/, Relevés complets 16/10/2023 → 13/11/2026)
Scellé 2025-26 ouvert par décision de Jeremy. Tables apprises sur la 1re moitié (→ 01/05/2025), 15 min réappris aussi.
- Décision du 56 reconstituée sur chaque bougie (decision56.py) : lecture k = bits go de l'export à 100 % ; contre le
  Relevé 5669 en 15 min (valide15.py), go56 (o) 99,7 % MNQ et MES, go56b (b) 98,5 % MNQ, 98,9 % MES.
- Seuils 0-35 % = mêmes trades (score jamais si bas). P&L des alertes > 0 dans les deux moitiés :
  15 min MNQ dès le seuil 0 (+3 515 / +1 410 $), aucun seuil ne fait mieux que 0 sur les deux moitiés ;
  15 min MES à 80 et 85 % (+1 025 / +940 $ à 80 %, 1,7 trade / mois, fantômes 11 %) ;
  5 min MNQ à tous les seuils, meilleur 70-75 % (+2 276 / +6 050 $ à 70 %, 8,6 trades / mois, fantômes 21 %) ;
  5 min MES : aucun (1re moitié négative partout).
- Gains répartis entre longs et shorts (sens.py) : pas seulement la dérive haussière. Pas de tirage au hasard fait ici.
- Tables Pine 5 min : fiable/tables_pine_5min.txt (même format que Strat5669_FIABLE ; part écoulée à l'heure de Paris).
- Contrôle au hasard du 5 min MNQ (fiable/hasard5.py, 1 000 tirages A / B / L par moitié) : seuil 70 %, 1re moitié
  p_A 0,083, p_B 0,155, p_L 0,073 ; 2de moitié 0,010 à 0,013. Seuil 75 % : 1re 0,08 / 0,16 / 0,09, 2de 0,004 à 0,009.
  Seuil 0 : 0,08 à 0,24. Aucun p sous 0,05/80 : candidat invalidé, ne bat pas B ni L dans la 1re moitié.

## 06/12/2026 — F15 sur un mois (fiable/f15_mois.py, hors protocole)
Exports reçus : Relevé complet 2/5/15 min du 05/11 au 04/12 seulement (historique profond non pris) → fiable/mois-2026-11. Simulation 2 min = alertes (44/45 MNQ, 41/41 MES). 2 min, un mois : MNQ sans filtre −2 400 $, F15k −1 584 $, F15b −299 $ ; MES −222 / +228 / +25. Contre retrait au hasard : p 0,14 à 0,78, rien de significatif. Les 4 shorts MNQ 5 min du graphique (03-04/12) n'existent qu'en lecture o (fuite) : jamais en lecture b, donc jamais en alerte, filtre ou pas. Test F15 2 min sur 3 ans toujours en attente des exports avec historique profond.
