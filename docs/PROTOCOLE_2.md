# Second protocole : couverture et dépôt de garantie

Écrit après la première étude, mais avant tout calcul de ces deux ajouts. Les gains de la
première couverture sont donc déjà connus. Ceux de la nouvelle couverture, et l'effet du dépôt
de garantie, ne le sont pas. Les données, le calendrier, les options et les frais ne changent
pas ([premier protocole](PROTOCOLE.md)).

## A. Une couverture qui suit le lien entre cours et volatilité

**Le problème.** Le delta de Black suppose que la volatilité ne bouge pas quand le cours bouge.
Or elle monte quand la bourse baisse. Le vendeur garde donc une exposition au marché.

**La correction principale : le delta de variance minimale** (Hull et White, 2017).

delta corrigé = delta de Black + vega / (S √T) × (a + b δ + c δ²)

où δ est le delta de Black. Les nombres a, b et c sont estimés sur toutes les options SPY de
14 à 100 jours et de delta entre 0,05 et 0,95, à partir de leurs variations d'un jour à
l'autre. À chaque vente, on n'utilise que les 36 mois précédents, avec au moins 12 mois. Les
ventes commencent donc en janvier 2009, et la comparaison porte sur les mêmes mois pour les
deux couvertures.

**Une seconde correction, sans estimation** : on suppose que la volatilité suit la pente du
smile au strike, comme dans un modèle à volatilité locale. Elle couvre toute la période et sert
de contrôle.

**Trois tests, sur SPY**, avec les mêmes erreurs types et une correction de Holm sur les trois :

1. **Moins de risque.** Le carré du gain quotidien, sommé par mois, est plus petit avec le delta
   de variance minimale.
2. **Moins de marché.** La sensibilité du gain mensuel au rendement du marché, en valeur
   absolue, diminue. On teste la pente de la différence des deux gains sur le rendement.
3. **Le gain reste.** Le gain moyen du vendeur, après frais, est encore positif.

Si les tests 1 et 3 passent, on dira que le gain ne vient pas seulement de la hausse de la
bourse. Si le test 3 échoue, on dira qu'il n'est pas démontré une fois la couverture améliorée.
QQQ et IWM sont rapportés avec leurs propres coefficients. La version assurée contre le krach
est rapportée aussi.

## B. Le dépôt de garantie

**La règle.** Le courtier rejoue la position avec une série de chocs sur le cours et exige la
pire perte. On compare deux exigences réelles :

- **minimale** : de −8 % à +6 %, dix points, au moins 0,375 $ par action couverte et par option
  vendue. C'est la règle affichée par
  [Interactive Brokers](https://www.interactivebrokers.com/en/trading/marginRequirements/marginPortfolio.php)
  pour les grands indices ;
- **stricte** : de −15 % à +15 %, comme
  [Schwab](https://www.schwab.com/learn/story/portfolio-margin-vs-regulation-t-margin).

La volatilité est tenue constante dans les chocs. Certains courtiers la font aussi bouger, ce
qui exigerait davantage.

**Ce qui se passe.** Chaque jour, à la clôture, on compare le capital restant à l'exigence. S'il
est plus petit, le courtier ferme tout de suite, sans délai : les options sont rachetées au
prix de vente affiché ce jour-là, et on attend la vente mensuelle suivante. À l'entrée, il faut
110 % de l'exigence. Sinon, la taille est réduite à ce qui passe.

**Ce qu'on rapporte**, pour des tailles de 1 à 20 fois le capital, avec et sans assurance :
croissance, pire chute, nombre de fermetures forcées, et la taille maximale permise. Pour savoir
si la fermeture forcée aide ou nuit, on compare, pour chaque position fermée, la perte au moment
de la fermeture à celle qu'on aurait eue en attendant l'échéance. Il y aura peu de cas : aucun
test n'est prévu, seulement la liste complète.

La couverture utilisée est celle de la première étude, puis le delta de variance minimale en
contrôle.

## Contrôles avant les résultats

- Sur un marché simulé où la volatilité suit le cours, la bonne correction doit réduire le
  risque. Sans ce lien, une correction nulle doit redonner exactement l'ancien résultat.
- L'exigence calculée pour un straddle non couvert doit correspondre au calcul à la main.

## Écarts au protocole

1. **Précision sur l'estimation.** Pour estimer a, b et c, on ne garde que la partie du
   mouvement de l'option que Black n'explique pas avec la volatilité de la veille. Le passage du
   temps et la courbure (gamma) sont donc retirés avant la régression. Choisi en écrivant le
   code, avant tout résultat.
2. **Conclusion du volet A.** Les tests 2 et 3 passent, le test 1 échoue. La règle demandait les
   tests 1 et 3 : on ne dit donc pas que l'indépendance du gain à la bourse est démontrée.
