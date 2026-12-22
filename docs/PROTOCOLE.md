# Protocole, écrit avant de voir les résultats

Ce fichier est enregistré dans l'historique git avant le premier calcul de gain ou de
prime. Il sert à ne pas choisir après coup le réglage qui donne le plus beau résultat.
Tout écart est noté à la fin.

## Questions

Une option est une assurance : son prix contient le risque que le marché s'attend à voir,
plus ce que les gens acceptent de payer pour ne pas avoir peur. On cherche à mesurer ce
supplément, puis à savoir qui le touche et ce qu'il risque.

1. La volatilité annoncée par les options dépasse-t-elle celle qui arrive ensuite ?
2. Ce supplément reste-t-il après les vrais frais, pour quelqu'un qui vend l'option et se
   couvre tous les jours ?
3. La peur de la baisse coûte-t-elle plus cher que l'espoir de la hausse ?
4. Les options savent-elles quelque chose que les cours passés ne disent pas ?
5. Le gain survit-il si le vendeur achète lui-même une protection contre le krach ?

## Ce qu'on sait déjà

Ces questions sont étudiées depuis vingt ans. Carr et Wu (2009), Bakshi et Kapadia (2003)
et Coval et Shumway (2001) trouvent une prime positive sur les indices américains. En
cherchant les données, on a aussi lu le résumé d'une étude publiée sur GitHub
(`options-lab`), qui trouve une prime moyenne de 2,7 points sur le VIX depuis 1990. Un
résultat positif aux questions 1 et 3 ne serait donc pas une découverte. L'intérêt est
dans les questions 2, 4 et 5, et dans la mesure du risque.

Avant d'écrire ce protocole, seuls ces contrôles ont été faits sur les données d'options :
nombre de lignes, prix manquants, largeur des fourchettes, et accord entre le cours de
l'indice et celui déduit de la parité call-put. Aucun gain ni aucune prime n'a été calculé.

## Données

| Source | Période | Rôle |
|---|---|---|
| Chaînes d'options SPY, prix d'achat et de vente à 16 h | 2008 à décembre 2025 | tests principaux |
| Mêmes données pour QQQ et IWM | 2011 et 2008 à décembre 2025 | réplication |
| VIX et autres indices de volatilité du Cboe (Yahoo Finance) | 1990 à décembre 2026 | histoire longue, autres marchés |
| Cours et dividendes de SPY, QQQ, IWM ; taux des bons du Trésor à 3 mois | 1993 à 2026 | risque réel, couverture, financement |

QQQ et IWM bougent avec SPY : ils vérifient que le résultat ne tient pas à un seul
produit, mais ne sont pas des preuves indépendantes.

## Calendrier des opérations

Une opération par mois, sans chevauchement. On entre à la clôture du jour où l'échéance
mensuelle précédente expire (troisième vendredi), sur l'option qui expire au troisième
vendredi suivant, et on garde jusqu'au bout. Chaque opération dure 28 ou 35 jours. Pour un
vendredi férié, on prend la séance d'avant.

## Choix des options

- Une cotation est valable si le prix d'achat est positif et inférieur au prix de vente.
- Le cours à terme vient de la parité call-put aux prix d'exercice proches du cours.
- La volatilité implicite et le delta sont recalculés par nous (modèle de Black), sur les
  options hors de la monnaie. Ceux du fichier ne servent que de contrôle.
- **Straddle** : call et put au prix d'exercice le plus proche du cours à terme.
- **Put et call à 25 delta** : le delta le plus proche de 0,25, accepté entre 0,20 et 0,30.
- **Ailes à 10 delta** : le delta le plus proche de 0,10, accepté entre 0,05 et 0,15.
- Une opération dont une jambe manque est écartée et comptée.

## Couverture et frais

La couverture en actions est refaite à chaque clôture avec notre delta. Le gain est
compté au-delà du taux sans risque : la prime reçue est placée, les actions sont financées,
les dividendes sont versés. À l'échéance, l'option vaut sa valeur intrinsèque.

Frais : on vend au prix d'achat affiché et on achète au prix de vente affiché, 0,65 $ par
contrat, 1 point de base sur chaque action échangée.

## Cinq tests principaux, tous sur SPY

1. **La prime existe.** Variance implicite de toute la bande d'options (formule du VIX)
   jusqu'à l'échéance, moins variance réalisée jusqu'à la même échéance, divisée par deux
   fois la volatilité implicite. L'unité est le point de volatilité.
2. **Elle est récoltable.** Gain moyen du vendeur de straddle couvert, après frais, en % du
   montant couvert.
3. **La baisse coûte plus cher.** Gain du vendeur du put à 25 delta moins gain du vendeur
   du call à 25 delta, tous deux couverts, aux prix milieu, par unité de vega.
4. **Les options en savent plus.** Prévision de la variance jusqu'à l'échéance : le VIX
   contre un modèle HAR nourri des seuls cours passés. Les deux sont recalibrés chaque mois
   avec le passé seulement, en logarithme. Perte QLIKE, test de Diebold et Mariano.
5. **Le gain survit à l'assurance.** Même vente de straddle, avec achat des deux ailes à
   10 delta, couverte, après frais, en % du montant couvert.

Erreurs types de Newey-West à 3 retards, tests bilatéraux, correction de Holm sur les cinq.
Un intervalle par bootstrap à blocs (10 000 tirages, blocs de 6 mois en moyenne) accompagne
chaque moyenne, parce que les gains d'un vendeur d'options sont très asymétriques.

**Règle de décision.** On répond « oui » si le test est significatif à 5 % après Holm, avec
le signe attendu, et si le signe est le même sur 2008-2016 et sur 2017-2025. Pour les tests
1, 2, 3 et 5, on indique si QQQ et IWM donnent le même signe et s'ils sont significatifs.
Sinon, on répond « pas démontré » et on donne l'effet le plus petit que l'étude pouvait voir.

## Contrôles de la machine, avant les résultats

- Le VIX reconstruit depuis nos options est comparé au VIX officiel, chaque jour.
- Le moteur de couverture est essayé sur des marchés simulés où l'on connaît la réponse :
  gain nul quand la volatilité vendue est la vraie, gain connu quand elle est trop chère.

## Analyses secondaires, rapportées quel que soit le résultat

- Probabilité de chute lue dans les options contre fréquence réelle, avec l'histoire du
  S&P 500 depuis 1928 comme second repère.
- Prime selon le prix d'exercice et selon la durée (une semaine, un mois, trois mois).
- Ne vendre que si le VIX dépasse la prévision du modèle HAR ; ne vendre que si le VIX est
  sous le VIX à trois mois. Pas d'autre règle, pas de seuil optimisé.
- Taille de position : croissance, pire perte et ruine selon le levier.
- Les pires mois, jour par jour.
- Autres marchés : Nasdaq, Dow Jones, or, pétrole, obligations, cinq grandes actions.
- 1990-2007 et 2026, périodes hors de nos données d'options, avec le VIX officiel.
- Robustesse : couverture faite un jour plus tard, frais doublés, entrée chaque semaine,
  sans octobre 2008 ni mars 2020.

## Écarts au protocole

1. **Strikes non cotés ce jour-là.** Le premier VIX reconstruit s'écartait de l'officiel de 20
   points les jours de krach : un strike ajouté plus tard à la cote comptait comme une
   option sans acheteur et coupait la bande trop tôt. Corrigé avant tout calcul de prime.
2. **Strike central.** Après la première exécution, le test 1 ne portait que sur 160 mois sur
   214, parce que le strike central choisi n'était parfois pas coté. On prend désormais le
   plus haut strike coté sous le cours à terme. Le test passe à 213 mois, la prime de +1,4 à
   +1,7 point ; la réponse reste « pas démontré ». Les quatre autres tests ne changent pas.
3. **Un mois manquant.** Le 17 septembre 2021, les prix d'achat du fichier dépassent les prix
   de vente. La règle de validité écarte ce mois des tests 1, 2, 3 et 5. Les
   calls à 10 et 25 delta manquent aussi pour l'opération de juillet 2014 (tests 3 et 5).
