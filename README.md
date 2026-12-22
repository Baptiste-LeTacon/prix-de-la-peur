# prix-de-la-peur

**Les options annoncent un risque. Celui qui arrive ensuite est-il aussi grand ? Et si la
peur est payée trop cher, peut-on gagner de l'argent en la vendant ?**

Réponse sur 18 ans d'options américaines (29 millions de cotations de SPY, QQQ et IWM, à moins
de 100 jours de l'échéance, de 2008 à 2025) : **la peur est payée trop cher 85 mois
sur 100, mais les autres mois coûtent très cher.** Le gain du vendeur survit aux frais. Il ne
survit pas clairement à l'achat d'une assurance contre le krach : c'est surtout le salaire de
celui qui porte ce risque.

![Gain mensuel d'un vendeur de variance](docs/img/mois.png)

*Chaque barre est un mois : volatilité annoncée par les options moins volatilité réalisée. Le
mois ordinaire rapporte 4 points. Mars 2020 en coûte 208.*

Le [rapport interactif](docs/index.html) (à télécharger puis ouvrir dans un navigateur) permet
de lire chaque mois et de choisir la taille de la position.

## Les cinq tests

Le [protocole](docs/PROTOCOLE.md) a été écrit et enregistré avant le premier calcul de gain.

| Question | Résultat sur SPY | Intervalle à 95 % | *p* après Holm | Réponse |
|---|---|---|---|---|
| Le gain reste-t-il après les frais ? | +0,25 % par mois | +0,08 à +0,43 | 0,019 | **oui** |
| Et avec une assurance contre le krach ? | +0,08 % par mois | −0,06 à +0,21 | 0,46 | pas démontré |
| La volatilité annoncée dépasse-t-elle la réalisée ? | +1,7 point | −0,7 à +3,5 | 0,45 | pas démontré |
| La baisse coûte-t-elle plus cher que la hausse ? | −0,9 point | −1,6 à −0,2 | 0,16 | pas démontré |
| Le VIX prévoit-il mieux que les cours passés ? | erreur 0,425 contre 0,429 | | 0,89 | pas démontré |

Les gains sont en % du montant couvert, au-delà du taux sans risque.

**Le « oui » a trois limites.** Le gain baisse : +0,38 % par mois jusqu'en 2016, +0,12 %
ensuite, ce qui n'est plus significatif seul. Environ 40 % vient du fait que la bourse a monté
pendant la période. Il se retrouve sur les petites entreprises (IWM, *t* = 3,7), pas sur le
Nasdaq (QQQ, *t* = 0,5).

**Pourquoi la troisième question reste ouverte.** Quelques mois pèsent plus que tous les
autres. Il faut plus de recul : avec le VIX officiel depuis 1990, la prime moyenne est de 2,9
points (*t* = 5,0). On la retrouve aussi sur l'or, le pétrole et les obligations.

## Ce que coûte une position trop grande

![Capital d'un vendeur de peur, avec et sans assurance](docs/img/capital.png)

*100 € en 2008, en couvrant cinq fois son capital chaque mois, frais compris. Échelle
logarithmique.*

Un courtier exige un dépôt de garantie et ferme la position quand le capital ne le couvre
plus. Croissance par an, avec le nombre de fermetures forcées sur 213 ventes :

| Taille | Sans courtier | Pire chute | Exigence minimale | Exigence stricte |
|---|---|---|---|---|
| 1 fois le capital | 3,0 % | −10 % | 3,0 % (0) | 3,0 % (0) |
| 3 fois | 8,7 % | −27 % | 8,7 % (0) | 8,7 % (0) |
| 5 fois | 13,9 % | −42 % | 13,9 % (0) | 2,7 % (165) |
| 10 fois | 23,5 % | −70 % | 12,0 % (67) | −3,4 % (211) |
| 15 fois | 24,5 % | −89 % | −13,7 % (164) | −10,7 % (213) |

L'exigence minimale rejoue des chocs de −8 % à +6 % sur le cours, la stricte de −15 % à +15 %.
Ce sont les règles affichées par Interactive Brokers et Schwab.

**La fermeture forcée coûte plus qu'elle ne protège.** À dix fois le capital, attendre
l'échéance aurait été préférable dans 84 % des cas. Le courtier rachète avant les derniers
jours, quand il reste de la prime à encaisser.

## Une couverture qui corrige le pari caché sur la bourse

La volatilité monte quand la bourse baisse, et la couverture habituelle l'ignore. Le vendeur
garde donc un pari sur la hausse. Le delta de variance minimale (Hull et White, 2017) apprend ce
lien sur les 36 mois passés. Un [second protocole](docs/PROTOCOLE_2.md) a été enregistré avant
les calculs.

| 201 ventes depuis 2009 | Habituelle | Corrigée | *p* après Holm |
|---|---|---|---|
| Gain quand la bourse monte de 1 % | +0,09 % | +0,03 % | < 0,001 |
| Gain moyen par mois, après frais | +0,27 % | +0,18 % | 0,027 |
| Risque quotidien (somme des carrés) | | −1 % | 0,84 |

Le pari disparaît presque et les deux tiers du gain restent. Mais le risque ne baisse pas,
alors que notre règle l'exigeait pour conclure : la correction se trompe lors des forts rebonds,
comme en mars 2020. Et depuis 2017, il ne reste que 0,05 % par mois.

## Comment ça marche

1. **Lire les prix.** Le cours à terme vient de la parité call-put. La volatilité implicite et
   le delta sont recalculés avec le modèle de Black.
2. **Mesurer le risque annoncé.** La formule du VIX, appliquée à toute la bande d'options
   jusqu'à l'échéance, puis comparée à la volatilité réalisée jusqu'à cette même échéance.
3. **Vendre et se couvrir.** Chaque mois, vente d'un call et d'un put au prix d'achat affiché,
   couverture en actions à chaque clôture, dividendes, financement, commissions.
4. **Tester.** Une opération par mois sans chevauchement, erreurs de Newey-West, bootstrap par
   blocs, correction de Holm sur les cinq tests.

## Pourquoi croire ces chiffres

- **Le VIX recalculé** depuis nos options est corrélé à 0,997 avec le VIX officiel, sur 4 512
  jours, avec un écart médian de 0,3 point. Ce contrôle a révélé une erreur de code qui
  effaçait 20 points les jours de krach.
- **Des marchés simulés** où la réponse est connue : gain nul quand la volatilité est vendue au
  juste prix, 5 points quand elle est vendue 5 points trop cher.
- **Un second calcul** (`studies/cross_check.py`), sans le moteur du projet, donne les mêmes
  gains mensuels à 0,98 de corrélation. Les deltas livrés avec les données, eux, sont faux
  certains mois de 2009.

## Analyses secondaires

- **Choisir ses mois aide peu.** Vendre seulement quand le VIX dépasse la prévision du modèle
  garde 183 mois sur 213 et réduit la pire chute de 9,9 à 7,2 points, mais l'écart entre mois
  gardés et mois évités n'est pas net. Attendre que le VIX repasse sous le VIX à trois mois fait
  manquer les mois les mieux payés, juste après un krach.
- **Une semaine ne suffit pas à payer les frais.** À sept jours, le gain est de 0,07 % avant
  frais et de 0,03 % après, non significatif.
- **Probabilité de chute.** Les options font payer une chute de plus de 10 % comme si elle
  arrivait 4,8 % du temps. Elle est arrivée 6 fois sur 214, soit 2,8 %. L'écart n'est pas
  prouvé (*t* = 1,8).
- **Robustesse.** Le gain principal reste significatif avec des frais doublés, une couverture un
  jour plus tard ou une vente chaque vendredi.

## Limites

- **Des données gratuites.** Les chaînes d'options viennent d'un miroir public du jeu de
  données de Philipp Dubach, dont la source première n'est pas établie. Elles ne sont pas
  recopiées ici.
- **Un vendeur passif.** Il ne réduit jamais sa position avant que le courtier la ferme. Les
  exigences sont calculées à volatilité constante ; un vrai courtier peut demander plus en crise.
- **Pas d'exercice anticipé**, alors que les options sur ETF le permettent.
- **Peu de krachs.** Tout ce qui concerne les extrêmes repose sur quelques mois.
- **Une couverture par jour**, à la clôture. Un professionnel se couvre aussi dans la journée.

## Reproduire

```bash
pip install -e ".[dev,figures]"
pytest
python studies/run.py            # environ 5 min, télécharge 1,6 Go d'options
python studies/run_margin.py     # couverture corrigée et dépôt de garantie, 2 min
python studies/cross_check.py
python studies/figures.py
python studies/build_report.py
```

Les opérations mois par mois sont dans `studies/results/` : `python studies/run.py --summary`
refait les statistiques sans télécharger les options.

| Fichier | Rôle |
|---|---|
| `data.py`, `calendars.py`, `book.py` | lire et ranger les cotations |
| `black.py`, `smile.py`, `strip.py` | prix, volatilité, probabilités, formule du VIX |
| `hedge.py` | vendre, couvrir, compter les frais |
| `tilt.py`, `account.py` | corriger la couverture, simuler le courtier |
| `forecast.py`, `stats.py` | prévoir la variance, tester |
| `simulate.py` | marchés artificiels pour contrôler le moteur |

Pour comprendre chaque notion et préparer un entretien : [docs/GUIDE.md](docs/GUIDE.md).

## Sources

Options : [miroir du jeu de P. Dubach](https://github.com/anahatsingh-ui/options-dataset-hist)
(licence MIT). Indices du Cboe et cours : Yahoo Finance. Méthode : Carr et Wu (2009), *Variance
Risk Premiums* ; Bakshi et Kapadia (2003), *Delta-Hedged Gains and the Negative Market
Volatility Risk Premium* ; Corsi (2009) pour le modèle HAR ;
Hull et White (2017), *Optimal Delta Hedging for Options*.

Projet d'apprentissage développé avec Claude, pas un conseil d'investissement.
