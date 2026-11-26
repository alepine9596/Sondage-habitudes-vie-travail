## Rapport : Habitudes de vie, travail et épanouissement
Sondage auto-déclaré, 104répondants.

*Les chiffres entre accolades sont remplis automatiquement par analyse_sondage.py, le reste du texte se modifie librement ici*

### Résumé

1. **Les habitudes de vie n'expliquent pas l'épanouissement au travail.** Ni l'alcool, ni le café, ni le sommeil, ni le sport, ni l'alimentation ne sont liés à l'épanouissement dans ce sondage.

2. Il existe un lien entre la carrière et l'épanouissement. Parmi les personnes qui envisagent changer de domaine, 10%
sont éparnouies (score de 4 ou 5), contre 71% de celle qui ne penses pas changer de domaine. Chez les répondants qui désirent quitter leur secteur, c'est 8% contre 68% qui veulent rester dans leur domaine. 

3. Avec l'âge, les répondant accumule de l'ancienneté (p=0,48) et les gens plus jeunes visent plus souvent une promotion.

4. **L'équilibre travail / vie personnelle** va de pair avec l'épanouissement (ρ = 0,26), mais ce lien reste modeste et n'est pas confirmé après correction des tests multiples.

5. Plusieurs pistes ne donnent rien tel que l'alcool et l'âge, la scolarité et l'ancienneté, le nombre de jours au bureau, etc... mais il peut être pertinant de les avoir pour faire d'autres analyses

### Profil des répondants

- 104 personnes ont répondu (103 à la question sur l'épanouissement). 1 ligne(s) identique(s) à une autre, conservée(s).
![Profil des répondants : âge, scolarité, mode de travail, domaine, ancienneté](figures/01_profil_repondants.png)

### Ce qui est lié à l'épanouissemennt

![Corrélation de chaque variable avec l'épanouissement au travail](figures/02_habitudes_vs_epanouissement.png)

| Variable | Catégorie | Force du lien (ρ) | Verdict |
|---|---|---|---|
| Équilibre travail / vie personnelle | Travail et Profil | 0,26 | ⚠️ Tendance à confirmer |
| Travail lié aux études | Travail et Profil | 0,16 | ❌ Aucun lien détecté |
| Temps de déplacement | Travail et Profil | 0,14 | ❌ Aucun lien détecté |
| Niveau de télétravail | Travail et Profil | -0,10 | ❌ Aucun lien détecté |
| Ancienneté dans le domaine | Travail et Profil | 0,05 | ❌ Aucun lien détecté |
| Âge | Travail et Profil | -0,03 | ❌ Aucun lien détecté |
| Scolarité | Travail et Profil | 0,02 | ❌ Aucun lien détecté |
| Consommation d'alcool | Habitudes de vie | -0,16 | ❌ Aucun lien détecté |
| Activités sociales | Habitudes de vie | -0,15 | ❌ Aucun lien détecté |
| Activité physique | Habitudes de vie | 0,09 | ❌ Aucun lien détecté |
| Habitudes alimentaires | Habitudes de vie | 0,08 | ❌ Aucun lien détecté |
| Repas au restaurant | Habitudes de vie | 0,08 | ❌ Aucun lien détecté |
| Café par jour | Habitudes de vie | 0,06 | ❌ Aucun lien détecté |
| Heures de sommeil | Habitudes de vie | -0,00 | ❌ Aucun lien détecté |

*"Aucun lien détecté" ne veut pas dire "Aucun lien".*
*Avec 103 répondants, on ne peut repérer que des liens d'au moins |p|≈0,29.*
*Un effet plus petit pourrait exister sans être visible ici*

### Le rapport à la carière

![Pourcentage de personnes épanouies selon le rapport à la carrière](figures/03_epanouissement_et_carriere.png)

-  **Envisager de changer de domaine:**
    10% d'épanouis (n=20) contre 71% (n=55). Effet fort (p ajusté< 0,001)
 - **Vouloir quitter son secteur:**
    8% d'épanouis (n=12) contre 
    68% (n=47). Effet fort (p ajusté= 0,002).

-  **Attention particulière:** Ces groupes sont petits et le lien peut aller dans les deux sens. On envisage de partir parce qu'on eu peu épanoui ou l'inverse. Ce sondage ne permet pas de savoir lequel.

### Les 10 hypothèses de départ et les 2 variantes de contrôle

| Code | Hypothèse | n | Mesure | Verdict |
|---|---|---|---|---|
| H1 | Âge ↔ ancienneté dans le domaine | 103 | rho = 0,48 | ✅ Lien modéré positif |
| H2 | Âge ↔ consommation d'alcool | 104 | rho = 0,06 | ⛔️ Aucun lien détecté |
| H3 | Âge ↔ consommation de café | 104 | rho = 0,24 | ✅ Lien faible positif |
| H4 | Âge ↔ niveau de scolarité | 96 | rho = 0,06 | ⛔️ Aucun lien détecté |
| H5 | Niveau de scolarité ↔ ancienneté dans le domaine | 95 | rho = -0,10 | ⛔️ Aucun lien détecté |
| H6 | Domaine d'études ↔ domaine de travail | 103 | V de Cramér = 0,60 | ✅ Lien fort |
| H7 | Jours au bureau (hybrides) ↔ épanouissement | 23 | rho = 0,09 | ⛔️ Aucun lien détecté |
| H7b | Mode de travail ↔ épanouissement (variante : tous les répondants) | 103 | epsilon² = 0,01 | ⛔️ Aucun lien détecté |
| H8 | Moyen de transport ↔ temps de déplacement | 104 | epsilon² = 0,34 | ⚠️ Lien fort, mais évident: sans déplacement il n'y a pas de moyen de transport! Voir H8b |
| H8b | Moyen de transport ↔ temps de déplacement (sans les personnes sans déplacement) | 86 | epsilon² = 0,00 | ⛔️ Aucune différence entre l'utilisation d'un véhicule personnel et du transpsort alternatif |
| H9 | Temps de déplacement ↔ épanouissement | 103 | rho = 0,14 | ⛔️ Aucun lien détecté |
| H10 | Épanouissement ↔ activités sociales | 103 | rho = -0,15 | ⛔️ Aucun lien détecté |

*Les p-valeurs de ces 12 tests sont corrigées ensemble (méthodes de Benjamini-Hochberg)*

### Autres liens observés

![Autres liens observés : âge, promotion, télétravail](figures/04_autres_liens.png)

- Plus les répondants sont âgés plus ils ont d'ancienneté ce qui est logique et les répondants moins âgés visent plus souvent une promotions
- Le télétravail fait en sorte que plusieurs répondants n'ont pas de temps de trajet pour aller au travail 

### Limites de l'analyse 

- **Taille de l'échantillon:** (104personnes): seuls les liens assez fort ont été analysé 
- **Méthode effectuer pour le sondage:** le sondage a été diffusé sur différents réseaux sociaux donc les résultats ne représentent pas l'ensemble de la population
- **La corrélation n'est pas causalité:** un lien ne dit pas quelle bariable influence l'autre
- **Grand nombre de tests effectués :** 285tests ont été effectués. Par hasard, quelques-uns paraissent significatifs. Les P-valeurs ont été corrigées et seuls les liens qui résistent à cette correction sont qualifiés comme "confirmés". 
- **Réponses auto-déclarées:** Les réponses en lien avec l'épanouissement et l'alimentation sont des perception de chaque répondant

###Comment effetuer la lecture des chiffres

- **p (rho, Spearman):** force et direction du lien entre deux échelles ordonnées, de -1 à 1. 
    - Autour de 0 : Aucun lien 
    - p > 0: plus une variable est élevée, plus l'autre l'est aussi
    - p < 0 : plus une variable est élevée, plus l'autre est faible
    - Moins de 0,1 en valeur abolue: négligeable
    - Entre 0,1 et 0,3 : faible
    - Entre 0,3 et 0,5 : modéré 
    - Plus de 0,5 : Fort 

- **V de Cramér:** mesure à quel point deux variable en carégories (sans ordre, comme le domaine d'études et le domaine de travail) sont liées
    - V =0: Aucun lien, connaître la catégorie de l'une ne dit rien sur l'autre
    - V = 1 : Lien parfait entre les catégories, connaître l'une permet de deviner l'autre à coup sûr
    - Moins de 0,1 : Négligeable
    -Entre 0,1 et 0,2 : faible
    -Entre 0,2 et 0,4 : modéré
    - Plus de 0,4 : fort

*Contrairement à p, V n'a pas de direction, il n'est jamais négatif car les catégories n'ont pas d'ordre.* 

- **p ajusté:** probabilité de voir un tel résultat par pur hasard, après correction pour le nombre de tests
    - sous 0,05 le lien est jugé comme "confirmé"

**Tous les tests sont détaillés dans le dossiers ```annexes/```. Ils ne sont pas nécessaires pour comprendre les conclusions de cette analyse 
