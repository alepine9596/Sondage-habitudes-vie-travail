## Rapport : Habitudes de vie, travail et épanouissement
Sondage auto-déclaré, {n_total} répondants.

*Les chiffres entre accolades sont remplis automatiquement par analyse_sondage.py, le reste du texte se modifie librement ici.*

### Résumé

1. {point_habitudes}

2. Il existe un lien entre la carrière et l'épanouissement. Parmi les personnes qui envisagent de changer de domaine, {pct_chg_oui}%
sont épanouies (score de 4 ou 5), contre {pct_chg_non}% de celles qui ne pensent pas changer de domaine. Chez les répondants qui désirent quitter leur secteur, c'est {pct_sect_non}% contre {pct_sect_oui}% qui veulent rester dans leur secteur. 

3. Avec l'âge, les répondants accumulent de l'ancienneté (ρ = {rho_h1}) et les gens plus jeunes visent plus souvent une promotion.

4. {point_equilibre}

5. Plusieurs pistes ne donnent rien, comme l'alcool et l'âge, la scolarité et l'ancienneté, le nombre de jours au bureau, etc., mais il peut être pertinent de les avoir pour faire d'autres analyses.

### Profil des répondants

- {phrase_repondants}

![Profil des répondants : âge, scolarité, mode de travail, domaine, ancienneté](figures/01_profil_repondants.png)

### Ce qui est lié à l'épanouissement

![Corrélation de chaque variable avec l'épanouissement au travail](figures/02_habitudes_vs_epanouissement.png)

{tableau_liens}

*« Aucun lien détecté » ne veut pas dire « aucun lien ».*
*Avec {n_ep} répondants, on ne peut repérer que des liens d'au moins |ρ| ≈ {seuil}.*
*Un effet plus petit pourrait exister sans être visible ici.*

### Le rapport à la carrière

![Pourcentage de personnes épanouies selon le rapport à la carrière](figures/03_epanouissement_et_carriere.png)

-  **Envisager de changer de domaine:**
    {pct_chg_oui}% d'épanouis (n={n_chg_oui}) contre {pct_chg_non}% (n={n_chg_non}). Effet {force_chg} (p ajusté {p_chg})
- **Vouloir quitter son secteur:**
    {pct_sect_non}% d'épanouis (n={n_sect_non}) contre 
    {pct_sect_oui}% (n={n_sect_oui}). Effet {force_sect} (p ajusté {p_sect}).

-  **Attention particulière:** Ces groupes sont petits et le lien peut aller dans les deux sens. On envisage peut-être de partir parce qu'on est peu épanoui, ou l'inverse. Ce sondage ne permet pas de savoir lequel.

### Les 10 hypothèses de départ et les 2 variantes de contrôle

{tableau_hypotheses}

*Les p-valeurs de ces 12 tests sont corrigées ensemble (méthode de Benjamini-Hochberg).*

### Autres liens observés

![Autres liens observés : âge, promotion, télétravail](figures/04_autres_liens.png)

- Plus les répondants sont âgés, plus ils ont d'ancienneté (ce qui est logique), et les répondants moins âgés visent plus souvent une promotion.
- Le télétravail fait en sorte que plusieurs répondants n'ont pas de temps de trajet pour aller au travail.

### Limites de l'analyse 

- **Taille de l'échantillon:** ({n_total} personnes) : seuls les liens assez forts ont été analysés.
- **Méthode utilisée pour le sondage :** le sondage a été diffusé sur différents réseaux sociaux donc les résultats ne représentent pas l'ensemble de la population.
- **La corrélation n'est pas causalité:** un lien ne dit pas quelle variable influence l'autre.
- **Grand nombre de tests effectués :** {total_tests} tests ont été effectués. Par hasard, quelques-uns paraissent significatifs. Les p-valeurs ont été corrigées et seuls les liens qui résistent à cette correction sont qualifiés de « confirmés ».
- **Réponses auto-déclarées:** Les réponses en lien avec l'épanouissement et l'alimentation sont des perceptions de chaque répondant.

### Comment effectuer la lecture des chiffres

- **ρ (rho, Spearman) :** force et direction du lien entre deux échelles ordonnées, de −1 à 1.
    - Autour de 0 : Aucun lien 
    - ρ > 0 : plus une variable est élevée, plus l'autre l'est aussi
    - ρ < 0 : plus une variable est élevée, plus l'autre est faible
    - Moins de 0,1 en valeur absolue : négligeable
    - Entre 0,1 et 0,3 : faible
    - Entre 0,3 et 0,5 : modéré 
    - Plus de 0,5 : Fort 

- **V de Cramér:** mesure à quel point deux variables en catégories (sans ordre, comme le domaine d'études et le domaine de travail) sont liées.
    - V = 0 : aucun lien, connaître la catégorie de l'une ne dit rien sur l'autre
    - V = 1 : Lien parfait entre les catégories, connaître l'une permet de deviner l'autre à coup sûr
    - Moins de 0,1 : Négligeable
    - Entre 0,1 et 0,2 : faible
    - Entre 0,2 et 0,4 : modéré
    - Plus de 0,4 : fort

*Contrairement à ρ, V n'a pas de direction : il n'est jamais négatif, car les catégories n'ont pas d'ordre.* 

- **p ajusté :** probabilité de voir un tel résultat par pur hasard, après correction pour le nombre de tests
    - sous 0,05 le lien est jugé comme "confirmé"

**Tous les tests sont détaillés dans le dossier `annexes/`.** Ils ne sont pas nécessaires pour comprendre les conclusions de cette analyse.
