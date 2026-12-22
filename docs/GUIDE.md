# Comprendre et défendre le projet

## En une minute

> « Une option est une assurance. J'ai voulu savoir si cette assurance est vendue trop cher, et
> qui en profite. Sur 18 ans d'options S&P 500, la volatilité annoncée dépasse la volatilité
> réalisée 85 mois sur 100. Un vendeur couvert chaque jour gagne 0,25 % du montant couvert par
> mois après frais. Mais s'il s'assure lui-même contre un krach, il reste moins
> d'un tiers du gain, et ce reste n'est plus significatif. J'en conclus que la prime paie surtout le risque
> de krach. »

## Les notions, dans l'ordre

**Volatilité.** L'ampleur typique des mouvements, ramenée à un an. Pour passer à un jour, on
divise par √252, soit environ 16 : une volatilité de 20 % donne des journées d'environ 1,3 %.

**Volatilité implicite.** Le prix d'une option dépend du cours, du strike, de la durée, du taux
et de la volatilité. Seule la volatilité ne s'observe pas. On cherche donc celle qui redonne le
prix du marché. C'est une façon d'exprimer un prix, pas une prévision pure.

**Volatilité réalisée.** Celle qui est arrivée : racine de la somme des rendements quotidiens au
carré, ramenée à un an.

**Prime de volatilité.** Implicite moins réalisée. On la mesure en variance, car c'est la
variance qu'on peut reproduire avec un portefeuille d'options, puis on divise par deux fois la
volatilité implicite pour revenir à des points de volatilité.

**Le VIX.** Il ne vient pas d'une seule option mais de toute la bande de strikes, pondérés par
1/K². Cette pondération donne un portefeuille dont le gain dépend de la variance et presque pas
du niveau du cours.

**Delta et couverture.** Le delta dit de combien l'option bouge quand l'action bouge de 1 $. En
détenant l'inverse en actions, le vendeur efface l'effet de la direction. Il reste un pari sur
l'ampleur des mouvements.

**D'où vient le gain.** Pour une option vendue et couverte, le gain d'une journée vaut environ
½ Γ S² (σ² Δt − r²). Le premier terme est le loyer encaissé, le second le coût du mouvement du
jour. Le gamma Γ est maximal près du strike : une fois le cours loin, l'option ne réagit plus.

**Probabilité risque-neutre.** La pente du prix du put selon le strike donne la probabilité de
finir sous ce strike, telle que le marché la paie. Elle est gonflée par l'aversion au risque.

## Questions probables en entretien

**Mars 2020 coûte 208 points au vendeur de variance, mais seulement 3,3 % au vendeur du
straddle. Pourquoi ?** Le straddle perd son gamma quand le cours s'éloigne du strike : après la
chute, il ne réagit presque plus aux mouvements. La variance, elle, additionne tous les
mouvements, où que soit le cours. C'est aussi pourquoi le pire mois du straddle est avril 2025 :
la chute y est arrivée près du strike, en quelques séances.

**Le test 1 dit « pas démontré » et le test 2 dit « oui ». N'est-ce pas contradictoire ?** Non.
Ils mesurent deux positions différentes. Le gain du straddle varie moins, parce qu'il est moins
exposé aux extrêmes. À moyenne comparable, une série moins bruyante se démontre plus vite.

**Est-ce de l'argent facile ?** Non. Le gain ressemble à celui d'un assureur sans réassurance. À
dix fois le capital, l'historique donne 23 % par an et une chute de 70 %. Avec un vrai dépôt de
garantie, la croissance tombe à 12 %, ou devient négative chez un courtier strict.

**Comment le courtier calcule-t-il le dépôt ?** Il rejoue la position avec une série de chocs sur
le cours et demande de pouvoir payer la pire perte. Près de l'échéance, l'exigence peut monter
même sans krach : la position devient très sensible à un choc autour du strike.

**La fermeture forcée protège-t-elle le vendeur ?** Rarement ici. Le courtier rachète avant
l'échéance, en payant la fourchette et en laissant la prime restante. À dix fois le capital,
attendre aurait été préférable dans 84 % des cas. Mais on ne le sait qu'après coup, et le
courtier, lui, se protège contre le cas restant.

**Pourquoi Newey-West ?** Des mois voisins peuvent se ressembler. L'erreur type habituelle
suppose qu'ils sont indépendants et serait trop optimiste.

**Pourquoi Holm ?** En posant cinq questions au seuil de 5 %, on a environ 23 % de chances d'en
voir au moins une réussir par hasard. Holm relève l'exigence.

**Pourquoi le delta de Black n'est-il pas parfait ?** Quand la bourse baisse, la volatilité
monte. Un vendeur couvert avec ce delta perd donc encore un peu quand le marché baisse. On le
voit : son gain a une sensibilité au marché de 0,11, qui explique environ 40 % de la moyenne.

**Comment l'avez-vous corrigé ?** Avec le delta de variance minimale de Hull et White : on ajoute
au delta de Black l'effet moyen du cours sur la volatilité, appris sur les 36 mois précédents.
La sensibilité tombe de 0,09 à 0,03 depuis 2009, et le gain de 0,27 à 0,18 % par mois.

**Est-ce une réussite ?** À moitié. Le pari sur la bourse disparaît presque et le gain reste
significatif. Mais le risque quotidien ne baisse pas, parce que la correction est une moyenne et
se trompe lors des forts rebonds. Comme la règle fixée d'avance demandait aussi moins de risque,
je ne dis pas que c'est démontré.

**Les puts sont plus chers en volatilité. Pourquoi ne rapportent-ils pas plus au vendeur ?**
Parce que les mois de baisse sont aussi plus agités : 20 % de volatilité réalisée au milieu de
la distribution, contre 12 % les mois de hausse. Une partie du surplus paie un risque réel.

**Que feriez-vous avec plus de moyens ?** Des options sur l'indice lui-même, de source
professionnelle, et une couverture dans la journée. J'étudierais aussi un vendeur qui réduit sa
position avant que le courtier ne l'y oblige.

## À savoir faire sans l'ordinateur

1. VIX à 32 : quel mouvement quotidien typique ? *(32 / 16 = 2 %)*
2. Un straddle à un mois vaut environ 0,8 × S × σ × √T. Avec S = 500, σ = 20 %, T = 1/12 :
   *(0,8 × 500 × 0,20 × 0,289 ≈ 23 $)*
3. Implicite 20 %, réalisée 25 % : gain du vendeur de variance ?
   *((0,04 − 0,0625) / 0,40 = −5,6 points, plus que l'écart de 5, car la variance est convexe)*
4. Pourquoi le vendeur gagne-t-il souvent et perd-il beaucoup ? Dessinez le graphique du README.

## Lire le code

Commencez par `hedge.py` (fonction `run`), le cœur du projet, puis `strip.py`, `tilt.py` et `account.py`, puis le test
`test_overpriced_options_earn_the_volatility_gap`. Essayez de changer la volatilité vendue dans
ce test et de deviner le résultat avant de le lancer.
