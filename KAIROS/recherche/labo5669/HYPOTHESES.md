# Hypothèses — Relevé complet (écrites AVANT d'être testées)

Protocole commun : construction 2019-2022, contrôle 2023-2024, scellé 2025-2026 fermé. Moteur
`complet/moteur.py` (règles Strat5669, 2 contrats, 1,25 $ par côté, 1 tick de glissement, stop d'abord).
Hasard au même nombre de trades, mêmes heures (référence A : sens au hasard, même part de longs).
Chaque test va au registre avec le nombre d'essais cumulé ; correction de Bonferroni par famille.
Une hypothèse est retenue seulement si p < seuil corrigé en construction ET en contrôle.

**Critère ajouté le 19/11 (après le rejet de M1, décision DAEMON), pour tout ce qui suit :** P&L net
positif (coûts compris) en construction ET en contrôle, en plus de battre le hasard (réf. A) et la
référence « long seulement » (réf. L, dérive haussière) avec correction des tests multiples.

## C1 — Témoin « tout ou rien » (écrit le 19/11, avant le test)
- Cible : résultat en R (P&L par contrat, coûts compris, divisé par le risque 2 ATR × valeur du point)
  d'un trade décidé à la clôture de chaque bougie, dans chaque sens, géométrie FIXE : stop 2 ATR,
  objectif 1 R, sortie au temps 16 bougies, sorties `fin` comprises.
- Variables : les 25 champs numériques de la fiche (sauf dt et les prix bruts), les 35 bits, plus
  quelques dérivés sans prix bruts : (h − l) / ATR, (c − o) / ATR, rendements sur 4 et 16 bougies / ATR,
  heure de Paris, jour de la semaine.
- Modèle : gradient boosting (HistGradientBoostingRegressor, 300 itérations max, taux 0,05, 31 feuilles,
  200 exemples par feuille minimum, arrêt précoce sur les 20 % les plus récents de 2019-2022).
  Un modèle par instrument et par sens.
- Mesures sur 2023-2024 : corrélation de rang (Spearman) prédiction / résultat ; R moyen par décile
  de prédiction.
- Stratégie témoin : entrer quand la prédiction dépasse son 98e centile mesuré sur la tranche
  d'arrêt précoce (sens à la plus forte prédiction si les deux passent), une position à la fois.
  2 tests (MNQ, MES) : seuil corrigé 0,025.
- Lecture : si le témoin ne trouve aucun avantage hors échantillon, les familles faites à la main
  ont peu de chances (elles utilisent les mêmes champs).

**Résultat C1 (19/11)** : aucun avantage hors échantillon (contrôle MNQ p = 0,056, MES p = 0,47 ;
corrélations de rang expliquées par le coût fixe en R). Voir registre C1-01, C1-02.

## Familles faites à la main (écrites le 19/11, avant le test)
Signal décidé à la clôture de la bougie i (champs de la fiche i), entrée à l'ouverture suivante.
Long et short en miroir ; si les deux sont vrais sur la même bougie, pas de trade. Pas d'entrée sur une
bougie `fin` (moteur). 2 000 tirages au hasard (réf. A). Moins de 30 trades en construction = non testé.
Seuil = 0,05 / nombre de tests de la famille ; le contrôle utilise 0,05 / nombre d'hypothèses retenues.

### F1 Tendance — géométrie fixe : stop 2 ATR, objectif 1,5 R, 16 bougies — 3 × 2 instruments = 6 tests (seuil 0,0083)
- T1 : TREND 1 h et 4 h haussiers (bits tr1h, tr4h) ET Dashator 1 h / 4 h terminés haussiers (k1 > 0, k4 > 0)
  ET flip Heishinator haussier (hei_L) : fin de repli dans la tendance.
- T2 : T1 ET TREND 15 min haussier ET Directionnor 4 h long (dirH = 1).
- T3 : T1 ET 0 ≤ e1 ≤ 1 (clôture HA au-dessus de l'EMA 50, à 1 ATR au plus : repli près de la moyenne).

### F2 Retour à la moyenne — géométrie fixe : stop 1,5 ATR, objectif 1 R, 8 bougies — 5 × 2 = 10 tests (seuil 0,005)
- M1 : climax d'achat sur la bougie (clx_L) → long ; climax de vente → short.
- M2 : divergence (div_L / div_S).
- M3 : pW ≤ −2 (close à 2 ATR ou plus sous le pivot weekly) ET hei_L → long ; pW ≥ 2 ET hei_S → short.
- M4 : Fibonacci. Swing haussier (fib_bas = 0) ET 0,5 ≤ fib ≤ 0,786 (repli de 50 à 78,6 %) ET hei_L
  → long ; swing baissier (fib_bas = 1) ET 0,5 ≤ fib ≤ 0,786 ET hei_S → short.
- M5 : zone Detector proche : detD ≤ 0,5 ATR ET hei_L → long ; detU ≤ 0,5 ATR ET hei_S → short.

### F3 Cassure — géométrie fixe : stop 2 ATR, objectif 1,5 R, 16 bougies — 3 × 2 = 6 tests (seuil 0,0083)
- B1 : cassure de trendline (tl_L / tl_S).
- B2 : cassure de niveau de séance ou Monday (lvl_L / lvl_S).
- B3 : (B1 ou B2) ET Feu ≥ 60 ET STRENGTH ≥ 60 → long ; (B1 ou B2 baissiers) ET Feu ≤ 40 ET STRENGTH ≤ 40 → short.

### F4 Filtre de régime — sur chacune des 11 hypothèses, géométrie de sa famille — 11 × 2 × 2 = 44 tests (seuil 0,00114)
- R1 : vr ≥ 1,2 (volatilité au-dessus de sa moyenne 96 bougies).
- R2 : ADX ≥ 25.

**Résultat F1-F4 (19/11)** : 65 tests sur 66 ne passent pas la construction. MNQ M1 (climax) passe le
critère d'alors (construction p = 0,0035, contrôle p = 0,0495) mais perd de l'argent dans les deux
périodes (−3 314 $, −1 465 $) et ne bat pas « long seulement » en contrôle (p = 0,084) : REJETÉ,
scellé fermé. C'est ce cas qui a fait ajouter le critère de P&L positif.

## Programme « objectifs de Jeremy » (écrit le 25/11, avant tout test)
Demande : Jeremy via DAEMON (25/11, 10h54). Objectifs jugés en lecture **alertes** uniquement :
(1) 40 % par an, soit un rapport gain annuel / pire creux ≥ 3 ; (2) prop firm : 6 % par mois presque tous les
mois, sans enfreindre une règle (FTMO 100k : 5 % par jour, 10 % au total ; Tradeify 50k : 2 000 $ EOD suiveur).

**Données.** Recherche : Relevés complets fiable/5min et fiable/15min (MNQ, MES), 17/10/2023 → 13/11/2026.
1re moitié (H1) → 01/05/2025 = choix ; 2de moitié (H2) = contrôle. H2 a déjà été vue dans l'étude des seuils du
25/11 : elle n'est donc qu'un contrôle partiel. **Examen** : export MNQ 5 min 01/01/2019 → 16/10/2023
(fiable/5min-avant/), SCELLÉ, ouvert une seule fois, après le gel des finalistes dans ce fichier (commit).

**Banc.** complet/moteur.py, une position à la fois par stratégie, entrée à l'ouverture suivante + 1 tick, stop + 1 tick,
1,25 $ par contrat et par côté. Décision du 56 : fiable/decision56.py. Score de fiabilité : tables fiable/seuils.py
apprises sur H1.

**Mesure de choix (H1 seulement).** Rapport R/C = P&L annualisé / pire creux (par contrat), avec au moins 60 trades et
un P&L > 0 sur H1. Pour éviter un pic isolé, chaque case est notée par la médiane de R/C sur elle et ses voisines
immédiates de la grille (k, R, N à ± 1 cran, même seuil). Le meilleur de chaque piste est retenu.

**Pistes.**
- A. MNQ 5 min, lecture b + score. Grille : stop k ∈ {1 ; 1,5 ; 2 ; 3 ; 4} × ATR ; objectif R ∈ {0,5 ; 0,667 ; 1 ; 1,5 ; 2} ;
  durée N ∈ {8 ; 16 ; 32 ; 64} bougies ; seuil de score ∈ {0 ; 60 ; 70 ; 80 %}. 400 cases.
- B. MNQ 5 min, lecture k (bougies 1 h / 4 h terminées, aucun fantôme), même grille de sorties, sans score : 100 cases.
- C. Sur la case retenue en A et en B : filtres Directionnor 4 h dans le sens (oui / non) × créneau (aucun ;
  09:00-12:00 + 15:30-18:00 Paris ; 09:00-22:00 Paris) × ADX (aucun ; ≥ 20 ; ≥ 25). 17 combinaisons par base, 34 cases.
- D. Combinaisons, 1 contrat par composante : D1 = MNQ 5 (meilleur de A ou C) + MNQ 15 min (sorties du 56, lecture b,
  seuil choisi sur H1 parmi 0 / 60 / 70 / 80 %) ; D2 = MNQ 5 + MES 15 min seuil 80 % (choisi le 25/11 en voyant les deux
  moitiés : signalé) ; D3 = les trois. 3 cases + 4 seuils MNQ 15.

**Finalistes.** 5 au plus : le meilleur de A, B, C, D, plus le suivant toutes pistes confondues s'il est distinct.
Contrôle sur H2 : P&L > 0 sur H1 et H2, et battre les références de hasard B et L sur H2 (1 000 tirages, mêmes
heures, même nombre de trades, mêmes sorties) avec p < 0,05 / nombre de finalistes. Le hasard sur H1 est donné pour
information (biaisé par le choix).

**Mesures des finalistes.** Taille maximale où le pire creux et le pire jour de la période de recherche restent sous
80 % des limites (FTMO 10 000 $ / 5 000 $ ; Tradeify 2 000 $ → 1 600 $) ; à cette taille : % par an, % par mois,
part de mois positifs, part de mois ≥ 6 %. Évaluations FTMO (phase 1 +10 %, phase 2 +5 %, 4 jours min) et Tradeify
(+3 000 $, consistance 40 %) depuis chaque jour de départ et en blocs de 5 jours (1 000 chemins de 250 jours) :
phase rapide à la taille maximale, phase financée à la moitié (part de mois ≥ 6 %, probabilité d'enfreindre une
règle en 12 mois).

**Résultat (25/11).** Sélection sur H1 : 541 cases. Meilleur R/C au plateau : A = seuil 80 %, stop 4 ATR, objectif
2 R, 64 bougies (R/C 1,29, au bord de la grille) ; B (lecture k) 0,25, presque rien ; C n'améliore pas A ; D3 (MNQ 5 +
MNQ 15 + MES 15) 2,31. Contrôle sur H2 : les 5 finalistes gagnent de l'argent (+1 157 à +2 436 $ par contrat) mais aucun
ne bat le hasard : p contre B de 0,13 à 0,25, contre L de 0,11 à 0,24, pour un seuil de 0,01. R/C sur H2 de 0,48 à 1,07.
**Aucun finaliste gelé ; l'examen 2019-2023 n'est pas ouvert** (il reste disponible pour une hypothèse future).
Objectifs : un R/C ≥ 3 n'est atteint par aucune case, même sur H1 (max 2,31, en combinaison) ; 6 % par mois avec
un creux sous 10 % demanderait un R/C proche de 7.

## H-ORACLE — prévoir la couleur finale du Dashator 1 h / 4 h (écrit le 25/11, avant tout test)
Idée de Jeremy, carte blanche du 25/11 11h17. L'avantage du graphique vient de la couleur FINALE (o) du Dashator 1 h /
4 h. Hypothèse : un modèle prévoit sign(o1) et sign(o4) mieux que la persistance (« la couleur en cours reste »).

**Population.** Bougies qui portent un déclencheur du 56 (bits sF / sM / hei / tl / lvl / clx / div), fiable/5min et
fiable/15min, MNQ et MES. Apprentissage sur H1 (17/10/2023 → 01/05/2025), test sur H2 (→ 13/11/2026).
**Cibles.** o1 > 0 et o4 > 0 (o = b de la dernière bougie du graphique dans la bougie 1 h / 4 h).
**Variables (connues à la clôture de la bougie signal).** b1, b4, part écoulée 1 h / 4 h ; chemin dans la bougie 1 h / 4 h
en cours (clôture − ouverture, plus haut − ouverture, ouverture − plus bas, en ATR du graphique) ; tous les champs
numériques et les 35 bits du Relevé complet de la bougie et des 3 précédentes (sauf les prix bruts) ; heure et minute.
**Modèle.** HistGradientBoostingClassifier, un par unité × instrument × 1 h / 4 h (8 modèles) ; 500 itérations max,
taux 0,05, 31 feuilles, 100 exemples par feuille min, arrêt précoce sur les 20 % les plus récents de H1.
**Référence « persistance ».** Signe de b ; probabilité = table de fiabilité (fiable/seuils.py, apprise sur H1).
**Métriques sur H2.** (1) précision et log-loss du modèle contre la persistance, pour o1 et o4 ; (2) gain de précision par
quart de part écoulée ; (3) calibration (déciles de probabilité) ; (4) **décision du 56** : sur les bougies où le reste du
56 est vrai (déclencheur sans opposé, pas `fin`, écart EMA ≤ 0,6), part de décisions égales à la décision du graphique
(lecture o), modèle (couleurs prévues) contre persistance (lecture b).
**Arrêt.** Si le gain de précision sur les décisions du 56 est inférieur à 2 points (moyenne des 4 cas unité ×
instrument), on s'arrête.
**Sinon (étape 4).** Décision du 56 avec les couleurs prévues (P ≥ seuil, seuil choisi sur des prévisions hors
échantillon de H1, validation croisée par blocs de temps), mesurée en alertes sur H2, une position à la fois, sorties du
56 : hasard A / B / L (1 000 tirages, seuil 0,05 / nombre de cas), R/C, % annuel, % mensuel, fantômes, trades nés après
coup. Examen 2019-2023 toujours scellé.

**Résultat H-ORACLE (25/11).** Sur H2, le modèle ne prévoit pas mieux la couleur finale que la persistance. Précision
o1 / o4 : de −0,9 à +0,02 point (5 min MNQ 1 h 88,99 % → 88,57 % ; 15 min MES 4 h 88,75 % → 87,88 %). Log-loss un peu
meilleure sur le 1 h (5 min MNQ 0,268 → 0,259), pas sur le 4 h. Aucun gain net par quart de part écoulée. Calibration
correcte (écart moyen 0,6 à 3,7 points). Décisions du 56 égales au graphique : persistance 85,8 à 92,1 %, modèle −1,30 à
+0,13 point, **moyenne −0,50 point** : sous le seuil de 2 points, ARRÊT. Étape 4 non faite, examen toujours scellé.

## H-SORTIE — couper un trade quand on SAIT qu'il est fantôme (écrit le 25/11, avant tout test)
Demande de Jeremy du 06/11 (« que les trades se stoppent immédiatement lorsqu'ils disparaissent au recalcul »), relayée
par DAEMON sous la carte blanche. La couleur finale de la bougie 1 h (puis 4 h) qui contient le signal est connue, sans
fuite, à sa clôture.

**Cas.** Lecture alertes (b), 56 d'origine (3 ATR, 0,667 R, 16 bougies), seuil de score 0 et 70 %, en 5 min MNQ,
15 min MNQ et 15 min MES. Fichiers fiable/, H1 (→ 01/05/2025) / H2 (→ 13/11/2026). Une position à la fois.
**Règles (stop, objectif et durée du 56 inchangés ; sorties au marché à l'ouverture suivante, 1 tick de glissement ;
stop / objectif testés d'abord dans chaque bougie).**
- S1 : à la clôture de la bougie 1 h qui contient la bougie signal, si sa couleur finale (o1) est contre le trade → sortie.
- S2 : S1, puis même règle à la clôture de la bougie 4 h du signal (o4), si le trade est encore ouvert.
- S3 : à la clôture de chaque bougie en position, si b1 ou b4 en cours est contre le trade → sortie.
- E1 : pas d'entrée au signal ; à la clôture de chaque bougie 1 h, s'il y a eu dans cette heure une bougie où le reste du
  56 est vrai (déclencheur sans opposé, pas `fin`, écart EMA ≤ 0,6) et que o1 et b4 de cet instant confirment ce sens
  (sens unique), et qu'aucun trade n'est ouvert → entrée à l'ouverture suivante, stop / objectif sur l'ATR de cet instant.
Soit 4 règles × 2 seuils × 3 cas = 24 tests (référence : le 56 sans règle, mêmes cas).
**Critère.** P&L > 0 sur H1 et H2, et battre le hasard B (sens du déclencheur) et L (long seulement) sur H2, avec les
mêmes règles de sortie appliquées aux entrées tirées au hasard (1 000 tirages, mêmes heures, même nombre de trades),
p < 0,05 / 24. Contrôle « sortie au hasard » (S1, S2, S3) : même nombre de sorties anticipées, au même moment (même
bougie de contrôle pour S1 / S2, même décalage pour S3), mais sur des trades tirés au hasard parmi ceux encore ouverts ;
l'information compte si moins de 5 % des tirages font aussi bien. Mesures : R/C, % annuel (taille FTMO 100k dans les
règles), nombre de sorties anticipées. Examen 2019-2023 toujours scellé.

**Résultat H-SORTIE (25/11).** Aucune des 24 règles ne passe. Seules S1 / S2 / S3 en 5 min MNQ à 70 % gagnent sur H1 et
H2, mais moins que le 56 seul (S1 : +654 / +2 895 $ par contrat contre +1 140 / +3 031 $), et le hasard B / L sur H2 donne
p de 0,004 à 0,021 pour un seuil de 0,05 / 24 = 0,002. La sortie anticipée sur la couleur finale ne fait pas mieux qu'une
sortie au hasard au même moment (p de 0,24 à 1,00) : couper le fantôme à la clôture 1 h / 4 h réalise une perte déjà
engagée et coupe autant de trades qui se seraient rétablis. S3 dégrade partout ; E1 perd partout (5 min MNQ H2 −3 210 $,
15 min MNQ H2 −5 440 $) : entrer après confirmation arrive trop tard. Examen toujours scellé.

## EXAMEN-1 — hypothèse GELÉE (écrite le 25/11 avant le dépôt de l'export, décision DAEMON)
- **Règle** : 56 en lecture alertes (b), MNQ 5 min, score de fiabilité p1 × p4 ≥ 70 % avec les tables 5 min de 2c79a6a
  (identiques à Strat5669_FIABLE a9301a8), FIXES, jamais réapprises ; part écoulée calculée comme le Pine (heure de Paris) ;
  score inconnu = pas de trade. Sorties du 56 : 3 ATR, 0,6667 R, 16 bougies. Une position à la fois, 2 contrats,
  1,25 $ par contrat et par côté, moteur complet/moteur.py.
- **Données** : Relevé complet MNQ 5 min du 01/01/2019 au 16/10/2023, jamais vu (KAIROS-data/fiable/5min-avant/). En
  plusieurs morceaux : concaténés, doublons d'horodatage retirés, rien d'autre. Décisions du 07/01/2019 (une semaine de
  mise en route) au 16/10/2023 00:00 exclu.
- **Critère de succès, un seul test, α = 0,05** : P&L > 0 ET p_B < 0,05 ET p_L < 0,05 (moteur.hasard, 1 000 tirages,
  graine 5669, mêmes heures, même nombre de trades, mêmes sorties ; p = (tirages ≥ P&L + 1) / 1 001).
- **Rapporté, hors critère** : R/C, % annuel à la taille FTMO 100k dans les règles, P&L par année, fantômes.
- **Aucun réglage modifié après avoir vu les données.** Script gelé : fiable/examen1.py (même commit). Essai à blanc sur
  les données de recherche (pas l'export) : 319 trades, +8 326 $, fantômes 21 %, identique à 2c79a6a.

**EXAMEN-1 SUSPENDU (25/11, 11h36)** : consigne de Jeremy, exclusivement MNQ et MES et données de 2023 à aujourd'hui ;
pas d'export 2019-2023. L'hypothèse et le script restent gelés (7f0c2d8), jamais exécutés sur des données d'examen.

## Programme 5 min — familles F1-F5 et témoin C1 (écrit le 25/11, avant tout test)
Consigne de Jeremy (11h36) : MNQ et MES seulement, 17/10/2023 → 13/11/2026 (fiable/5min). Plus de période jamais vue.
**Protocole.** H1 (→ 01/05/2025) = sélection, H2 = contrôle. Lecture alertes (b) ou bougie terminée (k), jamais o : les
champs du Relevé complet sont tous sans fuite. Moteur complet/moteur.py, une position à la fois, 2 contrats.
Références de hasard B (sens du déclencheur) et L (long seulement), 1 000 tirages, mêmes heures, même nombre de trades.
- **H1** : candidat si au moins 30 trades, P&L > 0, p_B et p_L < 0,05 / (nombre de tests de la famille). Pas de tirage si
  le P&L de H1 est ≤ 0 (le critère est alors déjà manqué).
- **H2** : P&L > 0, p_B et p_L < 0,05 / (nombre de candidats retenus sur H1), ET plateau : sur H2, la géométrie du
  candidat et ses 6 voisines (k ∈ {1 ; 1,5 ; 2 ; 3 ; 4} ATR, R ∈ {0,5 ; 0,667 ; 1 ; 1,5 ; 2}, N ∈ {8 ; 16 ; 32 ; 64}, ± 1 cran)
  ont au moins 5 cas sur 7 à P&L > 0 et un R/C médian > 0.
- Pour un candidat qui passe : R/C, % mensuel à la taille FTMO 100k dans les règles, part de mois positifs.
**Familles F1-F4.** Définitions et géométries (en bougies) identiques au 19/11 (complet/familles.py) : F1 T1-T3,
F2 M1-M5, F3 B1-B3, F4 = les 11 avec R1 (vr ≥ 1,2) ou R2 (ADX ≥ 25). 66 tests.
**Famille F5, entrées seules** (stop 2 ATR, objectif 1 R, 16 bougies), long / short en miroir :
SF flèche Signator forte ; SM flèche moyenne ; HEI flip Heishinator ; DIR Directionnor du graphique qui passe à 1 / −1 ;
DIRH Directionnor 4 h qui passe à 1 / −1 ; PIV pW ≤ −2 / ≥ 2 seul ; FIB swing haussier / baissier et 0,5 ≤ fib ≤ 0,786
seul ; DET detD ≤ 0,5 / detU ≤ 0,5 seul ; DK Dashator 1 h terminé (k1) qui change de signe dans le sens de k4.
9 × 2 instruments = 18 tests.
**Témoin C1** en 5 min : même modèle qu'au 19/11 (gradient boosting, tous les champs, cible R à stop 2 ATR, 1 R,
16 bougies), appris sur H1 (arrêt précoce sur ses 20 % les plus récents), stratégie au 98e centile, contrôle sur H2.
2 tests.

**Résultat programme 5 min (25/11).** Familles F1-F5, 84 tests : **aucun candidat sur H1**. 75 tests perdent de l'argent
sur H1 ; les entrées seules (F5) perdent toutes lourdement (ex. PIV MNQ −86 958 $, DET MNQ −61 383 $ par contrat : en
5 min, le coût par trade écrase le signal). Le plus proche : MNQ M1 climax + ADX ≥ 25, H1 +1 622 $, p_B = p_L = 0,003 pour
un seuil de 0,0011 (même famille que le candidat formel rejeté le 19/11). Témoin C1 : très bon dans l'échantillon (H1 MNQ
+35 952 $, MES +19 492 $) puis effondré sur H2 (MNQ +1 732 $, p_B 0,034, p_L 0,052 ; MES −890 $) pour un seuil de 0,025 :
sur-apprentissage, rien hors échantillon. Aucun contrôle H2 de famille n'a eu lieu (pas de candidat).

## CLX-ADX — hypothèse UNIQUE sur H2 (écrite le 25/11 avant le test, décision DAEMON)
Règle telle quelle, choisie sur H1 seulement (meilleur des 84 tests du programme 5 min, jamais regardée sur H2) :
MNQ 5 min, climax d'achat (clx_L) → long, climax de vente (clx_S) → short, si ADX ≥ 25 sur la bougie signal ; pas de
trade si les deux ; géométrie F2 (stop 1,5 ATR, objectif 1 R, 8 bougies) ; une position à la fois, 2 contrats, moteur
complet/moteur.py. Période : décisions du 01/05/2025 au 13/11/2026 (H2).
Critère, un seul test : P&L > 0 ET p_B < 0,05 ET p_L < 0,05 (moteur.hasard, 1 000 tirages, graine 5669).
Rapporté hors critère : gain par trade et par contrat, R/C, % annuel à la taille FTMO 100k dans les règles, mois positifs.
**Résultat CLX-ADX (25/11) : ÉCHOUÉ.** H2 : 1 701 trades, 49,0 % gagnants, −11 215 $ (2 contrats), p_B 0,29, p_L 0,19 ;
−3,30 $ par trade et par contrat, pire creux 14 496 $, R/C −0,50, 7 mois positifs sur 19.

## Programme NIVEAUX / HORIZON (écrit le 25/11, avant tout test) — 52 tests
Carte blanche de Jeremy (11h44). MNQ et MES, fiable/5min et fiable/15min, 17/10/2023 → 13/11/2026, champs sans fuite
(b / k, jamais o). H1 (→ 01/05/2025) = sélection, H2 = contrôle. Une position à la fois, 2 contrats, 1,25 $ par côté.

### P1 — réaction aux niveaux (36 tests)
Niveaux reconstitués exactement : pivots P weekly / mensuel / annuel, prix = close − pW × ATR (idem pM, pA ; ATR des
vrais prix, comme RELEVE_COMPLET f_dr). Bande de contact x = 0,1 ATR. Les cassures de niveaux de séance et de trendlines
(bits lvl, tl) sont déjà testées (B1, B2 du 19/11 et du programme 5 min) : non reprises.
- **PIV-R (rejet)** : bougie dont le plus bas touche la bande d'un pivot (W, M ou A) avec clôture précédente et clôture
  au-dessus du pivot → long ; miroir au-dessus → short.
- **PIV-C (cassure)** : clôture précédente sous un pivot et clôture au-dessus de pivot + 0,1 ATR → long ; miroir → short.
- **DET-R (rejet Detector, proxy à la clôture)** : detD ≤ 0,25 et bougie haussière (c > o) → long ; detU ≤ 0,25 et bougie
  baissière → short.
- Contexte, 1 au maximum : aucun ; Dashator 4 h terminé dans le sens (k4) ; Directionnor 4 h dans le sens (dirH).
3 événements × 3 contextes × 2 instruments × 2 unités (5, 15 min) = 36. Sortie testée : stop 1,5 ATR, objectif 1,5 R,
16 bougies (centre de la grille stop {1 ; 1,5 ; 2} × R {1 ; 1,5 ; 2} × N {8 ; 16 ; 32}).

### P2 — biais du jour en lecture terminée, séance US (16 tests)
- Biais : long si k4 > 0 ET Directionnor terminé = 1, short si k4 ≤ 0 ET Directionnor = −1, sinon rien. Deux variantes :
  Directionnor 4 h (dirH) ou 1 h (dirM).
- Entrée, deux variantes : (a) heure fixe, décision à la clôture de la bougie qui finit à 08:45 Chicago (ouverture US +
  15 min) ; (b) première bougie entre 08:30 et 14:00 Chicago portant un déclencheur du 56 (sF / sM / hei / tl / lvl / clx /
  div) dans le sens du biais. Entrée à l'ouverture suivante, 1 trade par jour et par instrument.
- Sortie : à la clôture de la bougie qui finit à 15:00 Chicago (fin de séance US), remplie à l'ouverture suivante, ou
  sortie `fin`, ou stop à k ATR du graphique (5 min : k = 8 ; 15 min : k = 4). Pas d'objectif.
2 biais × 2 entrées × 2 instruments × 2 unités = 16.

### Critères
- **H1** : au moins 30 trades, P&L > 0, p_B et p_L < 0,05 / 36 (P1) ou 0,05 / 16 (P2), 2 000 tirages (moteur.hasard,
  mêmes heures, même nombre de trades, mêmes sorties). Pas de tirage si P&L H1 ≤ 0.
- **H2** : P&L > 0, p_B et p_L < 0,05 / (nombre de candidats H1), ET plateau sur H2 : P1, la sortie centrale et ses
  6 voisines de la grille, au moins 5 sur 7 à P&L > 0 et R/C médian > 0 ; P2, stop {bas, centre, haut} (5 min 4 / 8 / 12,
  15 min 2 / 4 / 6) × décalage de l'entrée {−30 min, 0, +30 min} (a) ou du début de fenêtre {08:00, 08:30, 09:00} (b),
  au moins 6 sur 9 à P&L > 0 et R/C médian > 0.
- Finaliste : % annuel à la taille FTMO 100k et Tradeify 50k dans les règles, % mensuel, mois positifs, R/C, évaluations
  FTMO / Tradeify depuis chaque jour de départ (phase rapide à la taille maximale, phase financée à la moitié).

**Résultat NIVEAUX / HORIZON (25/11).** 52 tests, **aucun candidat sur H1**. 39 perdent de l'argent sur H1. Le rejet
Detector perd partout et lourdement (5 min MES −52 022 $ par contrat). Les seuls P&L positifs en MNQ viennent du contexte
k4 (4 h terminé dans le sens) ; le meilleur, 15 min MNQ cassure de pivot + k4, fait H1 +6 723 $ (188 trades) avec p_B 0,025
et p_L 0,008, pour un seuil de 0,0014. P2 (biais terminé, séance US) : meilleur 5 min MES biais 4 h, première entrée,
H1 +4 592 $, p_B 0,16. Pas de contrôle H2 (aucun candidat), pas de simulation de prop firm.

## PIVC-K4 — hypothèse UNIQUE sur H2 (écrite le 25/11 avant le test, décision DAEMON)
Règle telle quelle, choisie sur H1 (meilleur des 52 tests NIVEAUX / HORIZON), jamais regardée sur H2 : MNQ 15 min,
clôture précédente sous un pivot P (weekly, mensuel ou annuel ; prix = close − pX × ATR) et clôture au-dessus de P +
0,1 ATR, avec k4 > 0 → long ; miroir avec k4 ≤ 0 → short ; pas de trade si les deux ; stop 1,5 ATR, objectif 1,5 R,
16 bougies ; une position à la fois, 2 contrats (fiable/niveaux.py, evenements_p1 / contextes / issues_gen).
Période : décisions du 01/05/2025 au 13/11/2026. Critère, un seul test : P&L > 0 ET p_B < 0,05 ET p_L < 0,05 (2 000 tirages,
graine 5669). Rapporté hors critère : trades par mois, R/C, % annuel à la taille FTMO 100k et Tradeify 50k dans les
règles, mois positifs ; même règle sur MES 15 min pour information. S'il passe : liste des trades H2 en CSV.
**Résultat PIVC-K4 (25/11) : ÉCHOUÉ.** MNQ 15 min H2 : 220 trades (11,9 par mois), 41,8 % gagnants, −3 920 $ (2 contrats),
creux 9 041 $, R/C −0,28, 10 mois positifs sur 17 (tirages non faits : P&L ≤ 0). MES 15 min (information) : −7 275 $.
Programme de recherche clos (décision DAEMON).

## Programme EFFETS DOCUMENTÉS D1-D6 (écrit le 25/11, avant tout calcul) — 22 tests
Consigne de Jeremy (11h52) relayée par DAEMON. MNQ et MES, 17/10/2023 → 13/11/2026, bougies 5 min de fiable/5min (OHLC
seulement, plus k4 pour le filtre de D2). Heures en ET (America/New_York, depuis l'heure de Paris, changements d'heure
compris). Séance = 9:30-16:00 ET ; « clôture de la veille » = clôture de la bougie 15:55-16:00 ET du jour de bourse
précédent. Une position à la fois (un trade par jour au plus par règle), 2 contrats, entrée et sortie au marché à
l'ouverture d'une bougie avec 1 tick de glissement chacune, stop rempli au niveau + 1 tick, 1,25 $ par contrat et par côté,
stop testé avant l'objectif dans une même bougie. Rien n'est gardé la nuit. ATR journalier = moyenne sur 14 jours de
l'étendue vraie de la séance 9:30-16:00, jours précédents seulement.
- **D1 momentum intrajournalier** (Gao, Han, Li, Zhou 2018) : sens = signe du rendement clôture de la veille → 10:00 ET
  (D1a) ou 9:30 → 10:00 (D1b) ; entrée 15:30, sortie à la clôture de la bougie 15:55-16:00. 2 × 2 instruments = 4.
- **D2 ouverture (ORB)** : range 9:30-9:45 (D2-15) ou 9:30-10:00 (D2-30) ; première clôture de bougie 5 min au-delà du
  range avant 15:00 → entrée à l'ouverture suivante dans ce sens ; stop de l'autre côté du range ; sortie 15:55. Filtre :
  aucun, ou k4 dans le sens (sinon pas de trade ce jour-là). 2 × 2 × 2 instruments = 8.
- **D3 gap d'ouverture** : |ouverture 9:30 − clôture de la veille| > x × ATR journalier (x = 0,5 ; 1) → entrée à 9:30
  contre le gap, objectif = clôture de la veille (comblement), sinon sortie 11:00 ; pas de stop. 2 × 2 = 4.
- **D4 annonces** : CPI (8:30 ET) et FOMC (14:00 ET), regroupés ; sens de la première bougie de 15 min après l'heure ;
  entrée à la fin de ce quart d'heure, sortie 15:55. Calendrier : dates officielles (federalreserve.gov, bls.gov),
  récupérées et vérifiées avant le test ; à défaut, on le signale et on s'arrête pour D4. 1 × 2 = 2.
- **D5 tournant du mois** : long de 9:30 à 15:55 le dernier jour de bourse du mois et les 3 premiers du mois suivant.
  1 × 2 = 2.
- **D6 dernière heure** : sens = signe de (clôture 15:00 − ouverture 9:30) ; entrée 15:00, sortie 15:55. 1 × 2 = 2.

**Hasard « mêmes heures, autres jours ».** Pour chaque trade, un autre jour de bourse tiré au hasard dans la même moitié,
mêmes heures d'entrée et de sortie, même stop / objectif exprimés en ATR journalier de ce jour-là ; sens au hasard (réf. A,
même part de longs) et long seulement (réf. L). 2 000 tirages ; p = (tirages ≥ P&L + 1) / 2 001.
**Critères.** H1 : au moins 30 trades, P&L > 0, p_A et p_L < 0,05 / 22 (pour D5, long seul : p_L seulement). H2 : P&L > 0,
mêmes p < 0,05 / (nombre de candidats), ET plateau sur H2 : D1 fin du signal {9:55 ; 10:00 ; 10:05} × entrée {15:25 ;
15:30 ; 15:35} ; D2 range ± 5 min × sortie {15:55 ; 1 R ; 2 R} ; D3 x ± 0,25 × sortie {10:30 ; 11:00 ; 11:30} : au moins 6 sur
9 à P&L > 0 et R/C médian > 0 ; D4 attente {10 ; 15 ; 20 min} × sortie {15:00 ; 15:55}, D5 fenêtre {+2 ; +3 ; +4 jours} ×
entrée {9:30 ; 9:45}, D6 entrée {14:45 ; 15:00 ; 15:15} × sortie {15:50 ; 15:55} : au moins 4 sur 6 et R/C médian > 0.
Un candidat qui passe H1 puis H2 : DAEMON prévenu immédiatement, liste exacte des trades en CSV pour un vérificateur
indépendant ; puis tailles FTMO 100k / Tradeify 50k dans les règles, % annuel et mensuel, mois positifs, évaluations.

**Résultat D1-D6 (25/11).** Calendrier D4 : dates officielles (federalreserve.gov, bls.gov) récupérées par un agent,
62 annonces (25 FOMC, 37 CPI ; le CPI d'octobre 2025, jamais publié, est absent), 2024 vérifiée date par date.
22 tests, **aucun candidat sur H1**. Le plus proche : MNQ ORB 9:30-9:45 sans filtre, H1 +24 916 $ (380 trades, R/C 3,57),
p_A 0,021 et p_L 0,025 pour un seuil de 0,0023. Momentum de la dernière demi-heure (D1) et gap (D3) : rien. Tournant du
mois MNQ : H1 +7 732 $, p_L 0,15.
**Écart de protocole à signaler** : en vérifiant le banc avant le lancement (après le commit des règles), j'ai affiché le
P&L de chaque règle sur toute la période (H1 + H2). Les règles n'ont pas changé, mais H2 a été entrevue en total. On en
déduit H2 = total − H1 : MNQ ORB 15 min ≈ −12 400 $ sur H2 (il aurait échoué), MNQ ORB 30 min + k4 ≈ +8 700 $, MNQ tournant
du mois ≈ +11 500 $. Ces chiffres ne doivent pas servir à choisir une hypothèse sans le dire.

## ORB30-K4 — candidat GELÉ pour un TEST EN AVANT (écrit le 25/11, décision DAEMON)
Choisi en connaissant le total de H2 (écart signalé plus haut) : l'historique ne peut plus le valider, seul l'avenir le peut.
**Règles exactes (D2-30 + k4, fiable/effets.py).** MNQ (micro, 2 $ / point), heures ET (America/New_York).
1. Range = plus haut / plus bas des bougies 5 min de 9:30 à 10:00 ET (6 bougies, 9:30 à 9:55).
2. De la bougie 10:00 à la bougie 14:55 incluse : à la première clôture 5 min au-dessus du plus haut du range → long ;
   au-dessous du plus bas → short. Une seule tentative par jour.
3. Filtre : k4 = Dashator 4 h, dernière bougie 4 h TERMINÉE (corps HA / ATR) lu sur la bougie de cassure ; long seulement
   si k4 > 0, short seulement si k4 ≤ 0 ; sinon aucun trade ce jour-là.
4. Entrée au marché à l'ouverture de la bougie suivante (+ 1 tick de glissement) ; stop = l'autre côté du range (rempli
   au niveau + 1 tick) ; pas d'objectif ; sortie au marché à l'ouverture de la bougie 15:55 ET (− 1 tick). Stop testé sur
   le plus haut / plus bas de chaque bougie dès la bougie d'entrée. 2 contrats, 1,25 $ par contrat et par côté.
**Critère du test en avant (fixé maintenant).** Sur les 40 premiers trades à partir du 26/11/2026 : P&L > 0 ET p < 0,10
contre le hasard « mêmes heures, autres jours » (jours tirés dans la même période en avant, même stop en ATR
journalier, sens au hasard ; 2 000 tirages), calculé sur ces seuls trades. Aucune modification de règle pendant le test.
**Mesures descriptives ORB30-K4, 17/10/2023 → 13/11/2026 (H2 CONTAMINÉE ; fiable/orb30k4.py, trades dans
fiable/orb30k4_trades.csv).** 408 trades (11,0 par mois), 52,9 % gagnants ; H1 +15 724 $ (R/C 1,95), H2 +8 746 $ (0,89),
total +24 470 $ à 2 contrats (R/C 1,25). Par micro : pire creux 3 188 $, pire jour 890 $. FTMO 100k : 2 micros dans les
règles → 8,0 % par an, 0,64 % par mois, 27 mois positifs sur 38, 1 mois ≥ 6 % ; challenge réussi depuis 48 % des jours de
départ (aucun échec, le reste n'a pas assez de jours restants ; 464 jours médians) ; phase financée à 1 micro : 0 % de
règle enfreinte en 250 jours. Tradeify 50k : aucune taille dans les règles (creux d'un micro > 1 600 $), 1 micro enfreint
le plancher suiveur dans 90 % des fenêtres de 250 jours. Plateau sur H1 : 9 cases sur 9 positives, R/C médian 1,65,
mais décroissant avec la longueur du range (25 min : 4,16 ; 35 min : 0,71).

## ORB30-K4-R — variante de taille du test en avant (écrite le 25/11 avant toute mesure, décision DAEMON)
Même signal et mêmes sorties qu'ORB30-K4. Taille : risque fixe en $ par trade ; micros = arrondi inférieur de
(risque / (distance entrée → stop en points × 2 $)), au minimum 1 (pratique standard de l'ORB, non optimisée).
Risque du test en avant = le plus grand multiple de 50 $ tel que, sur 17/10/2023 → 13/11/2026, le pire creux reste
< 8 000 $ et le pire jour < 4 000 $ (règles FTMO 100k avec marge). Critère en avant identique : 40 premiers trades à partir
du 26/11/2026, P&L > 0 ET p < 0,10 contre le hasard « mêmes heures, autres jours », où chaque trade tiré au hasard reçoit la
même règle de taille avec sa propre distance de stop.
**Mesures descriptives ORB30-K4-R (H2 contaminée, fiable/orb30k4r.py).** Risque retenu pour le test en avant : **1 050 $
par trade** (1 à 12 micros, 3,6 en moyenne). Sur 17/10/2023 → 13/11/2026 : +40 574 $, creux 7 901 $, pire jour 1 068 $,
R/C 1,67 ; FTMO 100k : 13,2 % par an, 1,07 % par mois, 23 mois positifs sur 38, 2 mois ≥ 6 % ; challenge réussi depuis 47 %
des jours de départ (aucun échec, 287 jours médians). Tradeify 50k : aucune taille (minimum 1 micro, creux 3 188 $).
Corrélation journalière d'ORB30-K4 : avec D5 −0,01 (−0,03 les jours communs), avec le 56 alertes 15 min MNQ +0,10
(+0,22 les jours communs).
**ORB30-K4-R sur FTMO 100k, descriptif (H2 contaminée, fiable/orb30k4r_ftmo.py ; blocs de 5 jours, 1 000 chemins de
500 jours).** Challenge (réussi / échec / jours médians, historique puis blocs) : 1 050 $ 47 % / 0 % / 287 j, 80 % / 10 % /
222 j ; 1 500 $ 58 % / 3 % / 138 j, 80 % / 19 % / 140 j ; 2 000 $ 57 % / 21 % / 77 j, 66 % / 34 % / 93 j ; 2 500 $ 44 % / 38 % /
43 j, 61 % / 39 % / 65 j ; 3 000 $ 40 % / 47 % / 40 j, 57 % / 43 % / 50 j (le reste de l'historique : pas assez de jours).
Financé 12 mois : 1 050 $ règle enfreinte 0 % (historique) / 3 % (blocs), % mensuel médian 0,52 % (moyen 1,07 %) ; 700 $
0 % / 0 %, médian 0,39 % (moyen 0,64 %).

## Test en avant à plusieurs flux (gelé le 25/11, décision DAEMON, sans nouvelle mesure ni nouveau réglage)
Chaque flux est jugé séparément sur SES 40 premiers trades à partir du 26/11/2026 : P&L > 0 ET p < 0,10 contre son hasard.
- **FWD-1** : ORB30-K4 sur MNQ 5 min (règles plus haut, commit 11a81ad), et sa variante de taille ORB30-K4-R (risque
  1 050 $ par trade, commit 34a34a1). Hasard : « mêmes heures, autres jours », sens au hasard.
- **FWD-2** : ORB30-K4 sur MES 5 min (micro, 5 $ / point), exactement les mêmes règles que sur MNQ (range 9:30-10:00 ET,
  cassure en clôture 5 min de 10:00 à 14:55, filtre k4, stop de l'autre côté du range, sortie 15:55, 2 contrats). Même hasard.
- **FWD-3** : 56 de Strat5669_FIABLE, MNQ 5 min, fiabilité ≥ 70 % (tables 5 min de 2c79a6a / a9301a8), case « Graphique =
  alertes » cochée, sorties du 56 (3 ATR, 0,6667 R, 16 bougies), lu en ALERTES (les trades réellement signalés en direct),
  2 contrats. Hasard : moteur.hasard références B et L (mêmes heures, même nombre de trades, mêmes sorties), p < 0,10 pour
  les deux.
- **Portefeuille** FWD-1 + FWD-2 + FWD-3 à risque égal : rapporté pour information, pas comme critère.

## RATTRAPAGE des trades nés après coup (écrit le 27/11, avant toute mesure ; idée de Jeremy, 27/11 15h42)
MNQ et MES, 5 et 15 min (fiable/), 17/10/2023 → 13/11/2026 ; H1 → 01/05/2025, H2 après. Lecture sans fuite.
**Bougie d'origine i** : le reste du 56 est vrai (déclencheur sans opposé, pas `fin`, écart EMA ≤ 0,6), la décision est
vraie en lecture o (graphique) et fausse en lecture b (pas d'alerte).
**Instant de rattrapage j > i** : première bougie du graphique dont la clôture rend vraie la décision de la bougie i avec ce
qui est connu à cet instant : couleur 1 h de la bougie 1 h de i = b1[j] si j est encore dans cette bougie 1 h, sinon sa
valeur finale (bougie close) ; idem pour le 4 h. Rattrapage seulement si j − i < 16. Entrée au marché à l'ouverture de
j + 1 (1 tick de glissement), même sens ; durée max = 16 − (j − i) bougies ; sortie `fin` comme le 56.
**Variantes (3)** : (a) stop 3 ATR et objectif 0,6667 R recalculés depuis le prix d'entrée, ATR de la bougie j ;
(b) = (a), seulement si |clôture de j − prix d'entrée d'origine (ouverture de i + 1)| < 1 ATR (ATR de i) ;
(c) stop et objectif d'ORIGINE en prix absolus (ceux d'un trade entré à l'ouverture de i + 1) ; entrée seulement si la
clôture de j est strictement entre les deux.
**Tests** : 3 variantes × 2 instruments × 2 unités = 12. Flux de rattrapage seul, une position à la fois.
**Hasard** : entrées tirées au hasard (mêmes heures, même nombre de trades), stop 3 ATR / objectif 0,6667 R de la bougie
tirée, durée tirée dans la distribution des durées des rattrapages ; sens A (au hasard, même part de longs), B (sens du
déclencheur), L (long). 2 000 tirages.
**Critères** : H1 : au moins 30 trades, P&L > 0, p_A, p_B, p_L < 0,05 / 12. H2 : P&L > 0, mêmes p < 0,05 / (nombre de
candidats), plateau : (a, b) stop {2 ; 3 ; 4} ATR × objectif {0,5 ; 0,6667 ; 1} R, au moins 6 sur 9 à P&L > 0 et R/C médian > 0 ;
(c) sans réglage : positif sur H2 pour les deux instruments de la même unité.
**Mesures** (par moitié) : rattrapages par mois, % gagnants, R moyen ± IC 95 %, $ à 2 micros, creux ; apport au 56 en
lecture alertes : 56 seul contre 56 + rattrapage, une position à la fois, priorité au trade déjà ouvert.
**Contrôle anti-fuite** : sur 20 rattrapages tirés au hasard, vérifier que l'ouverture de j + 1 est postérieure à la
clôture de toutes les bougies lues (bougie j, et dernière bougie de la bougie 1 h / 4 h de i quand sa valeur finale est lue).
**CORRECTION de la définition (27/11, avant la mesure de la version corrigée).** La définition ci-dessus FUIT : exiger
que la décision soit vraie en lecture o à la bougie i, c'est filtrer sur la couleur FINALE des bougies 1 h / 4 h, encore
inconnue au moment du rattrapage tant que ces bougies ne sont pas closes (les rattrapages où la couleur redevient
défavorable ensuite, donc perdants, étaient retirés d'avance). Le contrôle anti-fuite prévu (heures des bougies lues) ne
pouvait pas le voir. Une première passe a été faite avec la définition fautive : 5 « candidats » sur 12 sur H1, sans valeur.
**Définition corrigée** : bougie d'origine i = reste du 56 vrai et décision fausse en lecture b (pas d'alerte), SANS
condition sur la lecture o ; le reste (instant j, variantes a / b / c, durée, hasard, critères) est inchangé. La mesure
corrigée est la seule qui compte. Correction aussi de la référence « 56 seul » (décisions non triées par bougie).
**Résultat RATTRAPAGE corrigé (27/11).** Anti-fuite : 20/20 dans chaque cas (bougies lues toutes closes avant l'entrée).
**Aucun candidat sur H1** (0 sur 12). 9 cas sur 12 perdent sur H1 ; le meilleur, 15 min MES (b), H1 +2 488 $ (112 trades,
R +0,10 ± 0,12), p_A 0,012 / p_B 0,015 / p_L 0,016 pour un seuil de 0,0042. Sur H2 (descriptif, aucun candidat), R moyen entre
−0,15 et +0,06. Apport au 56 en alertes (56 + rattrapage − 56 seul) : de signe changeant d'une moitié à l'autre (ex.
15 min MNQ (a) −4 685 $ sur H1, +5 657 $ sur H2), négatif sur les deux moitiés en 5 min MES. Avec la définition fautive,
le même calcul donnait 5 « candidats » : tout l'effet venait du filtre sur la couleur finale.

## INDEX — stop et objectif indexés sur le contexte du trade (écrit le 01/12/2026, avant toute mesure ; demande de Jeremy relayée par DAEMON)
Question : une géométrie qui CHANGE selon le contexte améliore-t-elle le 56 en lecture alertes ? (Déjà au registre : géométrie
fixe, 24 cases ; filtres de régime F4. Jamais une géométrie indexée.)
**Base** : 56 en lecture b (gob_L / gob_S = alertes), fiable/ 15 min puis 5 min, MNQ et MES, 17/10/2023 → 13/11/2026 ;
H1 → 01/05/2025 (apprentissage), H2 après (test, une seule lecture). Moteur complet/moteur.py (remplissage ouverture suivante
+ 1 tick, stop + 1 tick, 1,25 $ par contrat et par côté, 2 contrats, une position à la fois, sortie `fin`), sortie au temps
16 bougies inchangée. H2 a déjà servi à mesurer le 56 fixe (contaminée pour lui) ; aucune géométrie indexée n'y a été mesurée.
**Indexations (4, aucune autre)**, tranche lue à la clôture de la bougie de décision i (rien de postérieur) :
- I1 volatilité : vr = ATR14(i) / moyenne de l'ATR14 sur les 96 bougies finissant en i ; 3 tranches, bornes = terciles de vr
  sur les décisions du 56 (alertes) de H1.
- I2 séance, heure de Paris de l'ouverture de la bougie d'entrée i + 1 : Asie 0h-9h ; Londres/Europe 9h-ouverture US (9h30
  New York convertie en heure de Paris) ; Europe + US ouverture US-17h30 ; US seul 17h30-24h.
- I3 force du signal : GODLIKE (long : b1 ≥ 0,025 et b4 ≥ 0,025 ; court : b1 ≤ −0,025 et b4 ≤ −0,025, comme LUCIDBOTV2) contre
  « 56 seul » (le reste). Pour les entrées tirées au hasard, la tranche se lit de la même façon dans le sens tiré.
- I1×I2 : produit des deux (12 tranches).
**Apprentissage, H1 seulement** : grille stop {1,5 ; 2 ; 3 ; 4} ATR × objectif {0,5 ; 0,6667 ; 1 ; 1,5 ; 2} R (20 cases). Une
tranche reçoit sa propre géométrie seulement si elle compte ≥ 60 trades sur H1 dans la séquence du 56 à géométrie fixe ;
sinon 3 ATR / 0,6667 R. Pour chaque tranche admise, séparément : la case qui maximise le P&L H1 de la séquence ENTIÈRE du 56
où seule cette tranche change de géométrie (les autres restent à 3 / 0,6667) ; puis les choix des tranches sont réunis en
une règle (un seul passage, pas d'itération). Égalité : la première case dans l'ordre de la grille.
**Mesure sur H2 (12 + 4 = 16 tests : 4 indexations × 2 instruments × 2 unités)** : chaque règle indexée contre
(a) la géométrie fixe 3 ATR / 0,6667 R sur les mêmes alertes ; (b) le hasard : moteur.hasard références A (sens au hasard,
même part de longs), B (sens du déclencheur), L (long seulement), mêmes heures, même nombre de trades, la MÊME règle indexée
appliquée à chaque entrée tirée (tranche de la bougie tirée), 2 000 tirages. p = (tirages ≥ obs + 1) / (N + 1).
**Critères d'un candidat** : P&L H1 indexé > 0 ; P&L H2 indexé > 0 ET > P&L H2 fixe ; p_A, p_B, p_L sur H2 < 0,05 / 16
(0,0031). Un candidat n'est pas une solution : vérificateur indépendant (liste des trades) avant toute annonce.
**Rendu** : par indice × unité, fixe contre indexé, H1 et H2, en lecture alertes : trades, gagnants, perdants, P&L, pire
creux ; géométries retenues par tranche. Descriptif seulement : la case que H2 aurait choisie pour chaque tranche (stabilité).
**Résultat INDEX (01/12, fiable/indexe.py, indexe_resultats.csv, indexe_geometries.json).** Contrôle : la géométrie fixe
redonne la référence (MNQ 15 min H1 : 236 trades, +3 515 $). **Aucun candidat (0 sur 16).** Sur H2, aucune règle indexée ne
fait mieux que la géométrie fixe : 14 font moins bien, 2 sont identiques (I1×I2 en 15 min : aucune tranche n'atteint 60
trades, donc géométrie fixe partout). P&L H2 à 2 contrats, fixe → indexées (I1 / I2 / I3 / I1×I2) : MNQ 15 min +1 410 →
−1 859 / −703 / −6 343 / +1 410 ; MES 15 min +1 150 → −3 350 / −3 258 / −415 / +1 150 ; MNQ 5 min +2 848 → +1 220 / −2 588 /
+473 / −79 ; MES 5 min −3 718 → −5 108 / −5 220 / −5 553 / −5 840. Sur H1 (apprentissage) l'indexation gagnait 2 000 à
6 000 $ de plus dans presque tous les cas : c'est du surapprentissage. Le hasard fait aussi bien que la règle indexée sur H2
dans 8 à 89 % des tirages (p de 0,08 à 0,89). La géométrie que H2 aurait choisie diffère de celle de H1 pour presque
toutes les tranches (ex. MNQ 5 min, vr bas : 4 ATR / 2 R sur H1, 1,5 ATR / 0,5 R sur H2) : la bonne géométrie d'un contexte
ne se maintient pas d'une période à l'autre.

## F15 — bougies 15 min dans le sens du 56 en 2 min (écrit le 02/12/2026, AVANT d'avoir les données 2 min ; demande de Jeremy via DAEMON)
Question : en 2 min, exiger aussi la couleur Dashator 15 min dans le sens du trade évite-t-il des pertes ?
**Données** : Relevé complet (KAIROS/dataset/RELEVE_COMPLET.pine, inchangé) sur MNQ1! et MES1! en 2 min, à recevoir dans
~/ERGON/KAIROS-data/fiable/2min. Découpe : si l'export commence au plus tard le 17/10/2023, H1 = 17/10/2023 → 01/05/2025,
H2 = 01/05/2025 → fin ; sinon deux moitiés de même durée (date de coupure = milieu de la plage exportée). H2 lue une fois.
**Base** : 56 en lecture b (gob, alertes) sur 2 min, moteur complet/moteur.py, 3 ATR / 0,6667 R / 16 bougies, 2 contrats,
une position à la fois, coûts habituels.
**Filtres (3, aucun autre)**, ajoutés à la décision de la bougie 2 min i :
- F15k : couleur Dashator de la dernière bougie 15 min TERMINÉE dans le sens du trade = bit `da15m` du Relevé (lecture
  sans fuite du script : bougie [1], ou la bougie qui vient de finir quand la bougie 2 min se ferme après sa fin).
- F15b : Dashator 15 min de la bougie EN COURS tel que connu à la clôture de i, reconstruit en Python comme f_forming du
  script (HA close = moyenne OHLC réelle depuis le début de la bougie 15 min, HA open de la bougie, ATR 14 en RMA avec le
  range en cours ; HA et ATR des bougies 15 min terminées calculés sur les vrais prix 15 min de fiable/15min) ; long si
  corps > 0, court si ≤ 0 (comme le 1 h / 4 h du 56).
- F15kf : F15k ET |corps / ATR| de cette bougie 15 min terminée > médiane apprise sur les décisions du 56 de H1.
**Validation préalable de la reconstruction (avant toute mesure de P&L)** : la même reconstruction appliquée au 1 h doit
redonner le b1 exporté (signe identique ≥ 99 % des bougies) et la couleur 15 min terminée reconstruite doit redonner
`da15m` (≥ 99 %). Sinon F15b / F15kf sont déclarés non testables et seul F15k est mesuré.
**Tests** : 3 filtres × 2 instruments = 6. **Référence hasard** : retirer au hasard, parmi les décisions du 56 de la même
moitié, autant de décisions que le filtre en retire, puis enchaîner (une position à la fois) ; 2 000 tirages ;
p = (tirages ≥ obs + 1) / (N + 1).
**Critères d'un candidat** : P&L filtré > P&L sans filtre sur H1 ET sur H2 ; P&L filtré H2 > 0 ; p (H2) < 0,05 / 6
(0,0083). Un candidat n'est pas une solution : vérificateur indépendant avant toute annonce.
**Rendu** : par indice, sans filtre / F15k / F15b / F15kf, H1 et H2 : trades, gagnants, perdants, P&L, pire creux ; part des
pertes évitées et des gains perdus (trades du 56 sans filtre dont la décision est retirée : perdants retirés / perdants,
gagnants retirés / gagnants, et en $).
**Extension 5 min (écrite le 02/12, avant toute mesure ; question de Jeremy via DAEMON).** Même protocole F15 (F15k, F15b,
F15kf) appliqué au 56 en 5 min, MNQ et MES, sur fiable/5min, découpe habituelle H1 17/10/2023 → 01/05/2025, H2 → 13/11/2026,
lecture alertes, 3 ATR / 0,6667 R / 16 bougies, 2 contrats ; comparaison au 5 min sans filtre et aux retraits au hasard.
6 tests de plus : 12 au total (2 min + 5 min), seuil corrigé 0,05 / 12 = 0,0042 pour les deux unités. Définitions alignées
sur le code de Strat5669_FIABLE (302cb5f) : k = dernière bougie 15 min terminée (la bougie 15 min qui vient de finir quand la
bougie du graphique la ferme), corps HA > 0 long / ≤ 0 court = bit da15m ; b = bougie 15 min en cours reconstituée comme
f_fiForming (HA close = moyenne de l'ouverture, du plus haut, du plus bas réels depuis le début de la bougie 15 min et de la
clôture réelle de la bougie i ; HA open de la bougie 15 min = (HA open + HA close) / 2 de la précédente, calculés sur les vrais
prix 15 min). En 5 min, aucune bougie n'est à cheval sur deux bougies 15 min. Validation préalable inchangée (b1 exporté
redonné par la même reconstruction en 1 h, da15m redonné, ≥ 99 % des signes chacun).
**Résultat F15, extension 5 min (02/12, fiable/f15.py, f15_resultats_5min.csv).** Validation : la reconstruction redonne le
b1 exporté (signes 99,998 % MNQ / 99,9995 % MES, écart médian 0) et da15m (100 %) : F15b et F15kf testables. Référence sans
filtre identique à INDEX (MNQ H1 487 trades +762 $). **Aucun candidat (0 sur 6).** MNQ : les trois filtres améliorent H1
(+1 260 à +2 038 $ contre +762 $) mais dégradent H2 (F15k −52 $, F15b +631 $, F15kf −3 045 $ contre +2 848 $ sans filtre ;
p retrait 0,92 à 0,99). MES : le 56 perd sur les deux moitiés ; les filtres perdent moins (H2 F15k −1 773 $, F15b −2 588 $,
F15kf −1 080 $ contre −3 718 $) parce qu'ils prennent moins de trades : retirer au hasard le même nombre de décisions fait aussi
bien (p 0,09 à 0,32). Pertes évitées et gains perdus restent dans la même proportion (ex. MNQ H2 F15k : 76 perdants sur 201
évités, 13 328 $, contre 87 gagnants sur 216 perdus, 16 732 $). Le volet 2 min attend les exports.

## JOURNAL — ce qui distingue les gagnants des perdants des trades manuels de Jeremy (écrit le 03/12/2026, avant toute mesure ; demande de Jeremy via DAEMON)
**Données** : export Tradezella (~/ERGON/KAIROS-data/25k funded strategie J/trades_*.csv, lu sur place, jamais copié). US500 → Relevé
complet MES 15 min, US100 → MNQ 15 min (fiable/15min) ; XAUUSD et JP225 exclus ; entrées du 05/01/2026 au 13/11/2026.
Heures = heure de Paris (vérifié avant mesure sur les trades d'été : écart CFD − futures entrée / sortie médian 2,7 pts en heure
de Paris contre 13,4 pts en « CET fixe »).
**Unité** : une position = les lignes du même symbole et du même sens ouvertes à moins de 10 min de la précédente (entrées
fractionnées) ; P&L = somme des Net P&L ; gagnante si > 0. Les nombres de lignes sont aussi donnés.
**Lecture** : bougie 15 min i = la dernière CLOSE avant l'entrée (t + 15 min ≤ heure d'entrée) ; 1 h / 4 h en lecture b
(en cours, reconstituées) ou k (dernière terminée), jamais o. « Dans le sens » = long : > 0 / bit long ; court : ≤ 0 / bit court.
**Caractéristiques (12, liste fermée)** :
1 D1 : b1 dans le sens. 2 D4 : b4 dans le sens. 3 K4 : k4 dans le sens. 4 S56 : décision du 56 en lecture alertes (gob) dans
le sens sur l'une des bougies i−3 … i. 5 FORT : b1 et b4 tous deux au-delà de 0,025 dans le sens (seuil GODLIKE). 6 CLX : climax
dans le sens (bit climax achat pour un long, vente pour un court) sur l'une des bougies i−7 … i (2 h). 7 VR : vr ≥ 1 (volatilité
au-dessus de sa moyenne 96 bougies). 8 PIV : |pW| < 1 (vrai close à moins d'1 ATR du pivot P hebdo, le seul pivot hebdo du
Relevé). 9 HA15 : bougie HA 15 min i dans le sens (bit ha_up). 10 HEURE : entrée avant 16h00 Paris. 11 JOUR : lundi ou vendredi.
12 ETIRE : prix étiré dans le sens (e1 > 0,6 long, < −0,6 court, la borne d'extension du 56).
**Découpe** : H1 = 05/01 → 31/07/2026 (dont mars-avril), H2 = 01/08 → 13/11/2026.
**Mesures** : par caractéristique, présente / absente, H1 puis H2 : positions, gagnantes, perdantes, % gagnantes, P&L.
**Test** (12 tests, seuil 0,05 / 12 = 0,0042) : statistique = (taux de gagnantes présente − absente) sur H1 + même écart sur H2 ;
p bilatéral par 10 000 permutations des résultats à l'intérieur de chaque moitié. **Candidat** si : même signe de l'écart de
taux ET de l'écart de P&L moyen par position sur H1 et sur H2, au moins 5 positions dans chaque groupe et chaque moitié, et
p < 0,0042. Échantillon petit (environ 130 lignes) : seul un effet très fort peut passer ; un échec ne prouve pas l'absence d'effet.
**Descriptif à part (pas un test)** : fréquence de chaque caractéristique en mars-avril contre mai-13/11, positions par mois,
durée médiane des positions.
**Résultat JOURNAL (03/12, fiable/journal.py, journal_resultats.csv : agrégats seulement).** 125 lignes US500 / US100 du
05/01 au 13/11 → 70 positions (H1 43 : 27 gagnantes, +1 280 $ ; H2 27 : 10 gagnantes, −688 $) ; aucune entrée pendant une pause
de séance. **Aucun candidat (0 sur 12).** Plus petit p : PIV (close à moins d'1 ATR du pivot hebdo) 0,025, mais seulement 4 et
3 positions concernées (minimum 5 non atteint) ; S56 non testable sur H2 (aucune position). Aucune autre caractéristique ne
garde le même sens d'une moitié à l'autre avec un p sous 0,48. Échantillon très petit.
Descriptif mars-avril (8 positions, 7 gagnantes, +1 339 $) contre mai-13/11 (49 positions, 23 gagnantes, −605 $) : 4,0 positions
par mois contre 7,6 ; durée médiane 4,3 h contre 3,0 h ; 12 % de longs contre 57 % ; décision du 56 dans le sens dans l'heure
précédente 38 % contre 2 % ; Dashator 4 h dans le sens 38 % contre 65 % ; bougie HA 15 min dans le sens 88 % contre 63 % ; près
du pivot hebdo 25 % contre 6 % ; prix étiré dans le sens 25 % contre 45 % ; Dashator 1 h dans le sens, climax, volatilité :
proches (62/61 %, 50/49 %, 88/86 %).

## SETUP_J — setup manuel de Jeremy codé par TALOS (règle reçue de TALOS le 03/12/2026, préenregistrée telle quelle avant toute mesure)
Idée née en 2026 : **test hors échantillon sur MES 15 min du 17/10/2023 au 31/12/2025** ; 2026 (→ 13/11) sert au contrôle croisé
contre l'export du Pine SETUP_J et est rapporté à part. Relevé complet MES 15 min (fiable/15min), vrais prix, heures New York.
**Règle (TALOS)** : O = ouverture de la bougie 9h30 NY ; HS / BS = plus haut / plus bas depuis 9h30 jusqu'à la bougie examinée
incluse ; bougie examinée ouvrant à 9h30 ou après et fermant à 12h00 au plus tard. ATR = ATR 14 RMA des vrais prix (colonne
atr du Relevé) à la clôture de la bougie de rejet. SHORT : HS − O ≥ 1,0 ATR, mèche haute (h − max(o, c)) ≥ 40 % du range,
c < o ; LONG symétrique (O − BS ≥ 1,0 ATR, mèche basse ≥ 40 %, c > o). Entrée à la clôture de la bougie de rejet ; stop = haut
+ 2 ticks (short) / bas − 2 ticks (long) ; R = |entrée − stop|. 2 contrats : 1 à TP1 = 1 R, 1 à TP2 = 2 R ; après TP1, stop du
reste à l'entrée à partir de la bougie suivante ; stop et objectif dans la même bougie = stop ; TP1 et TP2 dans la même bougie
sans stop = les deux. Sortie au marché à la clôture de la bougie qui ferme à 16h00 NY. 1 trade par jour (le premier signal du
jour pour la variante), une position à la fois. Gagnant = P&L total > 0. Bougie suivante ouvrant au-delà d'un niveau : rempli à
l'ouverture.
**Filtres** : F1 corps HA 1 h ET 4 h de la dernière bougie terminée > 0 long / < 0 short (k1, k4 du Relevé) ; F2 corps HA 15 min
de la bougie de rejet dans le sens (bit ha_up) ; F3 |c − P| < 1,0 ATR, P = (H + B + C) / 3 de la semaine précédente en VRAIS prix
(semaine CME : du dimanche 17h00 au vendredi 16h00 Chicago) ; F4 short si c − MM20 ≥ −1,0 ATR, long si c − MM20 ≤ +1,0 ATR
(MM20 = SMA 20 des clôtures 15 min). F5 (56 dans l'heure) non codé dans le Pine : non testé.
**Deux comptes** : « Pine » (frais 0, remplissages aux prix exacts, pour le contrôle croisé) et « réaliste » (1,25 $ par contrat et
par côté, entrée et sorties au marché / stop avec 1 tick de glissement défavorable, objectifs au prix limite) : les critères se
lisent sur le réaliste. 5 $ / point.
**Tests (5)** : setup brut, F1, F2, F3, F4 chacun seul ; « tous les filtres F1-F4 » rapporté pour information. Seuil 0,05 / 5 = 0,01.
**Hasard (2 000 tirages)** : autant de trades que la variante sur la période, jours tirés parmi les jours de bourse, heure
d'entrée tirée dans la distribution des heures d'entrée de la variante, stop = haut + 2 ticks / bas − 2 ticks de la bougie tirée,
mêmes sorties ; sens A = au hasard (même part de shorts), sens B = contre le mouvement d'ouverture à cette bougie (short si
HS − O ≥ O − BS). p = (tirages ≥ obs + 1) / (N + 1).
**Candidat** si, sur 17/10/2023 → 31/12/2025 en compte réaliste : P&L > 0, P&L > 0 en 2024 ET en 2025, p_A et p_B < 0,01.
Puis vérificateur indépendant. **Contrôle croisé 2026** : jours, sens et prix d'entrée identiques à l'export Pine pour ≥ 95 % des trades.
**Rendu** : par variante et par année (2023 partiel, 2024, 2025, et 2026 à part) : trades, gagnants, perdants, P&L, pire creux.
**Résultat SETUP_J (03/12, fiable/setup_j.py, setup_j_resultats.csv ; liste des trades en compte Pine pour le contrôle croisé :
setup_j_trades.csv).** **Aucun candidat (0 sur 5).** Hors échantillon 17/10/2023 → 31/12/2025, compte réaliste : brut 448 trades,
214 gagnants, −4 671 $ (creux 5 561 $), perdant chaque année (2023 −760, 2024 −2 661, 2025 −1 250) ; sans frais (compte Pine)
−571 $. F1 −1 702 $ (165 trades), F2 −1 711 $ (247 ; seule année positive : 2025 +1 781 $), F3 −1 676 $ (54), F4 −5 802 $ (408) ;
F1-F4 ensemble 5 trades. p_A 0,19 à 0,90, p_B 0,06 à 0,90. 2026 (→ 13/11, hors critère, période où l'idée est née), compte
réaliste : brut −4 292 $ (185 trades), toutes les variantes négatives. Le contrôle croisé avec l'export Pine reste à faire. (Chiffres corrigés le 03/12 : la 1re passe comptait aussi le 16/10/2023.)

## DET-J et PIV-L — stop au Detector sur les trades de Jeremy, longs sur rejet de pivot (demande de Jeremy via DAEMON le 04/12/2026, préenregistré avant toute mesure)
**Données** : Relevé complet 15 min (fiable/15min) MES et MNQ, 16/10/2023 → 13/11/2026, heure de Paris. Journal Tradezella
(trades_20261203032354.csv, lu sur place, jamais copié ; seuls des agrégats sont écrits). US500 → MES, US100 → MNQ, rien d'autre.
**Niveau du Detector** : le Relevé n'exporte que la distance au bord PROCHE de la zone la plus proche (detU au-dessus, detD
au-dessous), mesurée depuis le close HA en ATR HA (ta.atr(14) du graphique HA). Close HA et ATR HA sont reconstitués depuis les
vrais prix (contrôle : e1 retrouvé à 5·10⁻⁶ près sur MES et MNQ). Niveau au-dessus = closeHA + detU × ATR_HA ; au-dessous =
closeHA − detD × ATR_HA. **2e Detector et bord LOINTAIN de la zone : non reconstituables** (les zones naissent d'un pivot du
VOLUME 5/5, absent du Relevé, et seule la zone la plus proche est exportée) ; les variantes « 2e Detector » ne sont pas faites.
Stop Detector = niveau + 2 ticks (short) / − 2 ticks (long) (marge par défaut du Pine). **Utilisable** si la distance
entrée → stop est entre 0,3 et 4 ATR (atr du Relevé, vrais prix ; bornes par défaut du Pine), sinon pas de stop Detector.
**Sorties communes** : moitié à TP1 = 1 R, moitié à TP2 = 2 R ; après TP1, stop du reste à l'entrée dès la bougie suivante ;
stop et objectif dans la même bougie = stop ; TP1 et TP2 dans la même bougie = les deux ; ouverture au-delà d'un niveau =
remplie à l'ouverture ; sinon sortie au marché à la clôture de la 32e bougie (8 h).

**DET-J (1 test)** : positions = regroupement de journal_manuel_complet.py (même compte, symbole, sens, ouvertes à ≤ 5 min de
la première ligne), entrée du 16/10/2023 au 13/11/2026. Bougie de référence k = dernière bougie 15 min close à l'heure
d'entrée (exclue si elle a fini plus d'1 h avant : pause de séance). Entrée rejouée = close de k ; chemin = bougies k+1 … k+32.
Stop réel : R = max des |Trade Risk| / Quantity des lignes de la position ; si toutes à 0 (stop déjà au BE), médiane des R non
nuls du même symbole. Stop Detector : short → zone au-dessus, long → zone au-dessous, lus sur k. Résultat en R par position =
moitié TP1 + moitié TP2 − frottement / distance du stop, frottement par position = 1,0 pt US500, 1,75 pt US100 (frais et
glissement du labo, 1,25 $ par contrat et par côté + 1 tick). $ à risque constant = 100 $ × R. Comparaison sur les positions
où le stop Detector est utilisable : stop réel contre stop Detector ; pour info, stop réel sur toutes les positions et stop
à distance fixe = médiane des distances Detector. **Hasard** : 2 000 permutations des distances Detector entre ces positions
(sens et entrée gardés) ; p = (tirages ≥ R total observé + 1) / 2 001. **Périodes** : avant 08/2025, 08-12/2025, jan-avr 2026,
mai-13/11/2026. **Candidat** si R total Detector > R total stop réel, Detector meilleur dans au moins 3 des 4 périodes (période
comptée si ≥ 5 positions), et p < 0,01.

**PIV-L (2 tests) et PIV-L-S (2 tests)** : MES et MNQ 15 min, H1 = 17/10/2023 → 01/05/2025, H2 = 01/05/2025 → 13/11/2026 (rien
n'est ajusté sur H1 : toutes les règles sont figées ici). Pivots P (relevé : niveau = vrai close − pX × atr ; P mesuré sur le
graphique HA comme à l'écran) : annuel pA (exporté seulement à partir de 2025), mensuel pM, hebdo pW. **Signal long** sur la
bougie i, pour un pivot L lu sur i, essayé dans l'ordre annuel > mensuel > hebdo : close i−1 > L (le prix vient du dessus),
bas i ≤ L, close i > L, mèche basse (min(o, c) − bas) ≥ 40 % du range. Entrée à l'ouverture de i+1 + 1 tick ; stop Detector
au-dessous lu sur i, utilisable ou pas de trade. 2 contrats (1 à TP1, 1 à TP2), 1,25 $ par contrat et par côté, 1 tick de
glissement sur entrée, stop et sortie au marché, objectifs au prix limite. Une position à la fois par instrument.
PIV-L-S = même règle, bougie de signal ouvrant entre 16h30 et 18h00 Paris.
**Hasard** (2 000 tirages, par moitié) : autant de longs que la variante, chaque trade tiré sur une bougie de la même moitié à la
même heure d'ouverture (hh:mm Paris) qu'un trade réel, avec stop Detector utilisable, mêmes sorties (trades tirés indépendants,
sans contrainte de non-chevauchement). p = (tirages ≥ P&L observé + 1) / 2 001, lu sur H2.
**Candidat** si P&L > 0 sur H1 ET sur H2 et p_H2 < 0,01.
**Total : 5 tests, seuil 0,05 / 5 = 0,01** ; essais cumulés 1 079 → 1 084. Tout candidat passe à un vérificateur indépendant
(réécriture à partir de ce texte seul) avant toute annonce. Hors champ : trendlines au 3e rebond (pas de décompte des rebonds),
entrées 2 min (pas de données 2 min).
**Résultat DET-J / PIV-L (04/12, fiable/det_piv.py, det_piv_resultats.csv : agrégats seulement). Aucun candidat (0 sur 5).**
DET-J : 127 positions US500 / US100 rejouables (2024-03 → 13/11/2026), 74 avec un stop Detector utilisable (53 sans zone du bon
côté ou hors 0,3-4 ATR). Distance médiane : stop réel 26,5 pts (3,2 ATR 15 min), Detector 21,4 pts (2,1 ATR). Sur les 74, en R
(100 $ de risque par position) : stop réel +8,7 R (+867 $), stop Detector −1,6 R (−160 $), distance fixe médiane +7,1 R. Par
période, réel / Detector : avant 08/2025 (18) −2,5 / −15,5 ; 08-12/2025 (14) −0,3 / −1,7 ; jan-avr 2026 (11) +2,9 / +2,5 ;
mai-13/11/2026 (31) +8,7 / +13,1. Detector meilleur dans 1 période sur 4 ; permutations des distances : médiane −6,7 R, p 0,19.
Stop réel sur les 127 positions : +3,3 R. US500 (57) réel +13,2 / Detector +1,1 ; US100 (17) réel −4,5 / Detector −2,7.
PIV-L (réaliste, 2 contrats) : MES H1 59 trades −2 488 $, H2 79 trades −2 029 $ (p 0,78) ; MNQ H1 65 trades −4 254 $, H2 56
trades −1 940 $ (p 0,72). PIV-L-S (16h30-18h) : MES H1 10 trades −1 266 $, H2 10 trades −720 $ (p 0,79) ; MNQ H1 9 trades
−233 $, H2 15 trades −2 038 $ (p 0,88). Pivot annuel : 0 signal sur H2 (pA exporté seulement à partir de 2025 et jamais touché
par le dessus avec rejet et stop utilisable sur H2), 3 / 6 sur H1.
**Vérificateur indépendant** (agent réécrivant à partir de ce texte seul) : même verdict sur les 5 tests (0 candidat). DET-J
retrouvé (74 positions ; R réel +9,0, Detector −1,6, p 0,21). Comptes PIV-L d'abord plus élevés chez lui : son script ne
bloquait pas la position ouverte (indice de sortie mal lu) ; corrigé, H1 identique au trade et au dollar près dès qu'un signal
est permis sur la bougie de sortie (lecture du vérificateur ; la mienne exige la bougie suivante), H2 à 1 trade près
(découpage par moitié). Aucune lecture ne rend un test positif sur les deux moitiés.
