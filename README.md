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

| Taille | Croissance par an | Pire chute | Risque de perdre la moitié en dix ans |
|---|---|---|---|
| 1 fois le capital | 3,0 % | −10 % | 0 % |
| 5 fois | 13,9 % | −42 % | 3 % |
| 10 fois | 23,5 % | −70 % | 27 % |
| 20 fois | ruine | −100 % | 75 % |

La dernière colonne rebat les mois par blocs, 5 000 fois.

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
- **Pas de dépôt de garantie.** Un courtier peut fermer la position au pire moment. Les
  tailles élevées seraient donc encore plus dangereuses en vrai.
- **Pas d'exercice anticipé**, alors que les options sur ETF le permettent.
- **Peu de krachs.** Tout ce qui concerne les extrêmes repose sur quelques mois.
- **La couverture dépend du modèle.** Un delta de Black ignore que la volatilité monte quand la
  bourse baisse, ce qui laisse au vendeur une exposition cachée au marché.

## Reproduire

```bash
pip install -e ".[dev,figures]"
pytest
python studies/run.py            # environ 5 min, télécharge 1,6 Go d'options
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
| `forecast.py`, `stats.py` | prévoir la variance, tester |
| `simulate.py` | marchés artificiels pour contrôler le moteur |

Pour comprendre chaque notion et préparer un entretien : [docs/GUIDE.md](docs/GUIDE.md).

## Sources

Options : [miroir du jeu de P. Dubach](https://github.com/anahatsingh-ui/options-dataset-hist)
(licence MIT). Indices du Cboe et cours : Yahoo Finance. Méthode : Carr et Wu (2009), *Variance
Risk Premiums* ; Bakshi et Kapadia (2003), *Delta-Hedged Gains and the Negative Market
Volatility Risk Premium* ; Corsi (2009) pour le modèle HAR.

Projet d'apprentissage développé avec Claude, pas un conseil d'investissement.
