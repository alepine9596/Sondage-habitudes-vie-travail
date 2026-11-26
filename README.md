# Habitudes de vie, travail et épanouissement 

Analyse en Python à partir de données recueillit à partir d'un sondage Google Forms sur les habitudes de vie, la carrière et les aspirations professionnelles. 

Au total, 104 personnes ont répondues au sondage. Le sondage a été publié sur différents réseaux sociaux tel que linkedin, Facebook, Instagram et Discord. 

** Question centrale: Qu'est-ce qui est lié à l'épanouissement au travail ? ** 

## Ce que l'analyse démontre 

1. Les habitude de vie n'explique pas l'épanouissement
    - L'alcool, le café, le sport et l'alimentation : aucun lien détecté avec l'épanouissement au travail

2. Le rapport à la carrière 
    - Les personnes qui envisagent de changer de domaine ont un épanouissement médian de 2,5 sur 5, contre 4 pour celles qui n'y pensent pas. 
    - C'est le même écart chez celle qui veulent quitter leur secteur. Médiane de 2 contre 4. 

3. L'équiibre travail / vie personnelle
    - l'équilivre entre le travail et la vie personnelle va de pair (p = 0,26)
    - Le lien reste modeste et n'est pas confirmé après correction de tests multiples

4. Avec l'âge, l'ancienneté augmente
    - (p = 0,48) et les plus jeunes visent plus souvent une promotion

Le détail, avec les tableaux et les chiffres exacts, est dans [`outputs/rapport.md`](outputs/rapport.md).

![Ce qui est lié à l'épanouissement au travail](outputs/figures/02_habitudes_vs_epanouissement.png)

![L'épanouissement selon le rapport à la carrière](outputs/figures/03_epanouissement_et_carriere.png)

## Les 10 hypothèses de départ

| Hypothèse | Résultat |
|---|---|
| Âge ↔ ancienneté dans le domaine | Lien modéré, positif |
| Âge ↔ consommation de café | Lien faible, positif (de justesse) |
| Domaine d'études ↔ domaine de travail | Lien fort |
| Moyen de transport ↔ temps de déplacement | Lien fort, mais évident (sans déplacement, pas de moyen de transport). Il disparaît quand on retire ces personnes. |
| Âge ↔ alcool, âge ↔ scolarité, scolarité ↔ ancienneté | Aucun lien détecté |
| Jours au bureau ↔ épanouissement (hybrides) | Aucun lien détecté (seulement 23 personnes) |
| Temps de déplacement ↔ épanouissement | Aucun lien détecté |
| Épanouissement ↔ activités sociales | Aucun lien détecté |

## Utilisation

```bash
pip install pandas numpy scipy matplotlib
python3 Projet_Sondage_v2.py
```
Le script cherche ```Data_Sondage.csv``` et crée le dossier ```outputs``` .
Options : ```--csv chemin/vers/fichier.csv```, ```--sortie dossier```, ```--perm 500```. 

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `Projet_Sondage_v2.py` | Script complet : nettoyage, tests statistiques, figures, rapport |
| `rapport_modele.md` | Texte du rapport. Le script y insère les chiffres. À garder à côté du script. |
| `Data_Sondage.csv` | Réponses au sondage (sans horodatage) |
| `outputs/rapport.md` | Rapport généré, en français courant |
| `outputs/figures/` | 4 figures principales |
| `outputs/annexes/` | Tests détaillés (Spearman, V de Cramér, Kruskal-Wallis, régressions) et qualité des données |

## Méthode

- Deux échelles ordonnées : 
    - Corrélation de Spearman (ρ) avec un intervalle de confiance de 95%
- Deux catégories : 
    - V de Cramér corrigé avec p-valeur par pémutation 
- Une échelle ordonnée selon des groupes:
    - test de Kruskal-Wallis et epsilon²
- Tests multiples : 
    - les p-valeurs sont corrigées par la méthode de Benjamini-Hochberg (FDR)
    - Aucun lien est "confirmé" que s'il résiste à cette correction
- Graine aléatoire fixe (SEED 42):
    - Les résultats sont reproductibles
- Nettoyage automatique : 
    - Accents abîmés par l'encodage
    - Fautes de frappe
    -Réponses non ordonnables traitées comme manqutes
    - Le détail est dans `outputs/annexes/qualite_donnees.csv`

## Limites de l'analyse

- L'échantillonnage : 
    - 104 répondants, ceci est un petit échantillonnage 
    - Seuls les liens assez forts sont détectables
    -La mention "Aucun lien détecté" ne signifie pas "Aucun lien"
- Sondage partagé sur les réseaux sociaux : 
    - Les résultats ne représentent pas toutes la population
- Correction n'est pas causalité : 
    - Changer de domaine peut être la cause ou la conséquence d'un faible épanouissement
- Réponse auto-déclarées : 
    - Les répondants ont classés eux-mêmes leurs épanouissement ainsi que la qualité de leurs alimentations sur un échelel de 1 à 5
- L'horodotage a été retiré 
- les réponses ouvertes (texte libre) sont conservées dans les données 


## Auteure 

Alexandra Lépine