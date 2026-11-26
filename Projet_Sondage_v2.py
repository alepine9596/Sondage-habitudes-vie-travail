"""
Analyse du sondage « Habitudes de vie, travail et aspirations professionnelles ».

Question centrale : qu'est-ce qui est lié à l'épanouissement au travail ?

Ce script :
  1. charge et nettoie les réponses du Google Form (export CSV, séparateur « ; » ou « , ») ;
  2. teste les 10 hypothèses de départ (test adapté à chaque paire de variables, correction FDR) ;
  3. mesure le lien entre l'épanouissement et toutes les autres variables ;
  4. produit un rapport lisible (rapport sondage.md) et 4 figures principales ;
  5. range les tests exhaustifs (Spearman, V de Cramér, Kruskal-Wallis, régressions) dans annexes/.

Utilisation :
    python analyse_sondage.py
    python analyse_sondage.py --csv data/Data_Sondage.csv --sortie outputs --perm 5000

Dépendances : pandas, numpy, scipy, matplotlib.
"""

from __future__ import annotations

import argparse
import io
import itertools
import textwrap
import unicodedata
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # rendu sans affichage à l'écran
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy import stats

## Paramètres généraux
SEED = 42
ALPHA = 0.05
MIN_EFFECTIF_CATEGORIE = 7  # Modalités regroupées dans Autre sous ce seuil
MIN_EFFECTIF_GROUPE = 5  # Taille minimale d'un groupe pour Kruskal-Wallis

## Palette de couleurs
SURFACE = "#fcfcfb"
ENCRE = "#264653"
ENCRE_2 = "#5E625C"
ATTENUE = "#A8A8A2"
GRILLE = "#e6e4dd"

PRINCIPALE = "#386641"
SECONDAIRE = "#6A994E"
ACCENT = "#BC4749"
CLAIR = "#A7C957"
CHAUD = "#DDBEA9"


RAMPE_PRINCIPALE = ["#D8E2C8", "#A7C957", "#6A994E", "#588157", "#386641"]

CMAP_DIVERGENTE = LinearSegmentedColormap.from_list(
    "terre_sauge",
    [
        "#BC4749",  # Négatif fort
        "#E5C7BE",  # Négatif faible
        "#F5F4EF",  # neutre
        "#A7C957",  # Positif faible
        "#386641",  # Positif fort
    ],
)

CMAP_SEQUENTIELLE = LinearSegmentedColormap.from_list(
    "sauge_seq", ["#F5F4EF", "#D8E2C8", "#A7C957", "#6A994E", "#386641"]
)

## Dictionnaire des variables
MOT_CLES_COLONNES = {
    "tranche": "age",
    "niveau de scolarité": "scolarité",
    "cafés": "café",
    "alcool": "alcool",
    "dormez": "sommeil",
    "activité physique": "sport",
    "activités sociales": "social",
    "habitudes alimentaires": "alimentation",
    "restaurant": "restaurant",
    "mode de travail principal": "mode_travail",
    "au bureau": "jours_bureau",
    "équilibre": "équilibre",
    "déplacement": "déplacement",
    "moyen de transport": "transport",
    "épanoui": "épanouissement",
    "promotion": "désire_promotion",
    "rester dans votre secteur": "rester_dans_secteur",
    "changer de domaine": "changement_domaine",
    "champ d": "travail_lié_au_domaine_étude",
    "principalement étudié": "domaine_étude",
    "quel domaine travaillez": "domaine_travail",
    "depuis combien": "ancienneté",
}

## Variables ordinales
ORDINALE = {
    "age": ("age", ["18 à 24 ans", "25 à 34 ans", "35 à 44 ans", "45 à 54 ans", "55 à 64 ans", "65 ans et +"], 1),
    "scolarité": (
        "scolarité",
        ["Secondaire", "DEP", "Cégep", "Universitaire 1er cycle", "Universitaire 2ème cycle", "Universitaire 3ème cycle"],
        1,
    ),
    "café": ("café", ["0", "1", "2", "3", "4 ou plus"], 0),
    "alcool": (
        "alcool",
        ["Jamais", "Moins d'une fois par semaine", "1 à 2 fois par semaine", "3 à 4 fois par semaine", "5 fois ou plus par semaine"],
        0,
    ),
    "sommeil": ("sommeil", ["5 heures ou moins", "6 heures", "7 heures", "8 heures", "9 heures et +"], 5),
    "sport": (
        "sport",
        [
            "Aucune, je ne fais pas de sport",
            "Moins d'une heure par semaine",
            "Entre 1 heure et 2 heures",
            "Entre 2 heures et 3 heures",
            "Entre 3 heures et 4 heures",
            "5 heures ou plus",
        ],
        0,
    ),
    "social": ("social", ["Aucune", "Entre 1 heure et 4 heures", "Entre 5 heures et 9 heures", "10 heures ou plus"], 0),
    "alimentation": ("alimentation", ["Très mauvaise", "Mauvaise", "Moyenne", "Bonne", "Excellente"], 1),
    "restaurant": ("restaurant", ["Aucune fois", "1 fois par semaine", "2 à 3 fois par semaine", "4 à 5 fois par semaine"], 0),
    "niveau_teletravail": ("mode_travail", ["Présentiel", "Hybride", "Télétravail"], 0),
    "déplacement": (
        "déplacement",
        ["Aucun", "Moins de 30 minutes", "Entre 30 minutes et 60 minutes", "Entre 1 heure et 2 heures", "2 heures et plus"],
        0,
    ),
    "travail_lié_au_domaine_étude": ("travail_lié_au_domaine_étude", ["Non", "Oui, partiellement", "Oui, directement"], 0),
    "ancienneté": (
        "ancienneté",
        ["Moins d'un an", "1 à 2 ans", "3 à 5 ans", "6 à 10 ans", "11 à 20 ans", "20 ans ou plus"],
        0,
    ),
}
## Corrections des fautes de frappe
ALIAS_MODALITÉS = {"mois d'un an": "moins d'un an"}
## Réponses volontairement non ordonnables
NON_ORDONNABLES = {"scolarité": {"autre"}, "travail_lié_au_domaine_étude": {"je n'ai pas de formation spécialisée"}}
LIKERT = ["équilibre", "épanouissement"]  # Échelles de 1 à 5

NOMINALE = [
    "age_groupe",
    "scolarité_groupe",
    "mode_travail",
    "transport_groupe",
    "désire_promotion",
    "rester_dans_secteur",
    "changement_domaine",
    "domaine_étude_groupe",
    "domaine_travail_groupe",
]
## Paires redondantes par construction
DOUBLE_PAIRE = {
    ("age", "age_groupe"),
    ("scolarité", "scolarité_groupe"),
    ("niveau_teletravail", "mode_travail"),
}

LIBELLES = {
    "age": "Âge",
    "scolarité": "Scolarité",
    "café": "Café par jour",
    "alcool": "Consommation d'alcool",
    "sommeil": "Heures de sommeil",
    "sport": "Activité physique",
    "social": "Activités sociales",
    "alimentation": "Habitudes alimentaires",
    "restaurant": "Repas au restaurant",
    "niveau_teletravail": "Niveau de télétravail",
    "déplacement": "Temps de déplacement",
    "travail_lié_au_domaine_étude": "Travail lié aux études",
    "ancienneté": "Ancienneté dans le domaine",
    "jours_bureau": "Jours au bureau (Hybride)",
    "équilibre": "Équilibre travail / vie personnelle",
    "épanouissement": "Épanouissement au travail",
    "age_groupe": "Âge par groupe",
    "scolarité_groupe": "Niveau de scolarité par groupe",
    "mode_travail": "Mode de travail",
    "transport_groupe": "Moyen de transport par groupe",
    "désire_promotion": "Désire une promotion",
    "rester_dans_secteur": "Reste dans son secteur",
    "changement_domaine": "Envisage de changer de domaine",
    "domaine_étude_groupe": "Domaine d'études par groupe",
    "domaine_travail_groupe": "Domaine de travail par groupe",
}
ORDRE_VARIABLES_ORDINALE = list(ORDINALE) + LIKERT


def lib(nom: str) -> str:
    return LIBELLES.get(nom, nom)


## Utilitaires
def fr(x: float, d: int = 2) -> str:
    """Nombre au format français (virgule décimale)."""
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}".replace(".", ",")


def fmt_p(p: float) -> str:
    """p-valeur pour un titre : « < 0,001 » ou « = 0,012 »."""
    if p is None or np.isnan(p):
        return "—"
    return "< 0,001" if p < 0.001 else f"= {fr(p, 3)}"


def fdr(p_values) -> np.ndarray:
    """Correction de Benjamini-Hochberg en ignorant les NaN."""
    p = np.asarray(p_values, dtype=float)
    out = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    if ok.any():
        out[ok] = stats.false_discovery_control(p[ok], method="bh")
    return out


def force_rho(r: float) -> str:
    a = abs(r)
    return "négligeable" if a < 0.1 else "faible" if a < 0.3 else "modéré" if a < 0.5 else "fort"


def force_v(v: float) -> str:
    return "négligeable" if v < 0.1 else "faible" if v < 0.2 else "modéré" if v < 0.4 else "fort"


def force_eps2(e: float) -> str:
    return "négligeable" if e < 0.01 else "faible" if e < 0.06 else "modéré" if e < 0.14 else "fort"


## Chargement et nettoyage des données
def nettoyage_texte(serie: pd.Series) -> pd.Series:
    """Normalise les accents (NFC), l'apostrophe typographique et les espaces."""
    s = (
        serie.str.normalize("NFC")
        .str.replace("’", "'", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )
    return s.mask(s == "")


def reparer_accents(texte: str) -> str:
    """Répare les accents abîmés (ex. « scolarit√© » ou « scolaritÃ© »), causés par un CSV enregistré puis relu avec le mauvais encodage."""
    for marqueur, encodage in (("√", "mac_roman"), ("Ã", "cp1252")):
        if marqueur in texte:
            try:
                repare = texte.encode(encodage).decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
            print(f"Attention : accents abîmés dans le CSV (encodage {encodage} lu à la place d'UTF-8), réparés automatiquement.")
            return repare
    return texte


def lecture_csv(chemin: Path) -> pd.DataFrame:
    """Lit le CSV en détectant l'encodage (UTF-8 avec ou sans BOM, sinon cp1252) et le séparateur."""
    octets = chemin.read_bytes()
    texte, encodage_utilise = None, None
    for encodage in ("utf-8-sig", "cp1252"):
        try:
            texte = octets.decode(encodage)
            encodage_utilise = encodage
            break
        except UnicodeDecodeError:
            continue
    if texte is None:
        raise ValueError(f"Impossible de lire {chemin} : encodage non reconnu. Enregistrer le fichier en CSV UTF-8.")
    if encodage_utilise != "utf-8-sig":
        print(f"Attention : {chemin.name} n'est pas en UTF-8, lu en {encodage_utilise} ; vérifier les accents.")
    texte = reparer_accents(texte)
    entete = texte.splitlines()[0]
    sep = ";" if entete.count(";") > entete.count(",") else ","
    return pd.read_csv(io.StringIO(texte), sep=sep, dtype=str, keep_default_na=False, na_values=[""])


def sans_accent(texte: str) -> str:
    """Minuscules sans accents, pour comparer les mots-clés avec les en-têtes quel que soit l'encodage des accents."""
    decompose = unicodedata.normalize("NFKD", str(texte))
    return "".join(c for c in decompose if not unicodedata.combining(c)).lower()


def charger(chemin: Path) -> pd.DataFrame:
    brut = lecture_csv(chemin)
    brut.columns = [str(c).strip() for c in brut.columns]
    brut.columns = list(nettoyage_texte(pd.Series(brut.columns)))

    renommage = {}
    for mot_cle, nom in MOT_CLES_COLONNES.items():
        trouvees = [c for c in brut.columns if sans_accent(mot_cle) in sans_accent(c)]
        if len(trouvees) != 1:
            entetes = "\n".join(f"  - {c}" for c in brut.columns)
            raise ValueError(
                f"Le mot-clé « {mot_cle} » correspond à {len(trouvees)} colonne(s) "
                f"({trouvees}) ; attendu : exactement 1.\n"
                f"En-têtes lus dans le CSV :\n{entetes}"
            )
        renommage[trouvees[0]] = nom
    df = brut.rename(columns=renommage)[list(MOT_CLES_COLONNES.values())].copy()  # Horodatage écarté

    for col in df.columns:
        df[col] = nettoyage_texte(df[col])
    return df


def correction_fautes(serie: pd.Series) -> pd.Series:
    """Remplace les fautes de frappe connues (ALIAS_MODALITÉS) par la forme correcte."""
    corrigee = serie.str.lower().map(ALIAS_MODALITÉS)
    return corrigee.where(corrigee.notna(), serie)


def def_regle(serie: pd.Series, modalités: list[str]) -> pd.Series:
    """Remplace chaque réponse par l'écriture exacte définie dans la liste des modalités."""
    regle = {m.lower(): m for m in modalités}
    mappee = serie.str.lower().map(regle)
    return mappee.where(mappee.notna(), serie)


def luminance(couleur: str) -> float:
    """Luminance relative d'une couleur hexadécimale."""

    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = to_rgb(couleur)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def couleur_texte(fond: str) -> str:
    """Texte foncé ou blanc, selon le meilleur contraste avec la couleur de fond."""
    lf = luminance(fond)

    def contraste(autre):
        return (max(lf, autre) + 0.05) / (min(lf, autre) + 0.05)

    return ENCRE if contraste(luminance(ENCRE)) >= contraste(1.0) else "white"


def encodage_ordinal(serie: pd.Series, labels: list[str], debut: int, tolerees=frozenset()):
    table = {lab.lower(): debut + i for i, lab in enumerate(labels)}
    cles = serie.str.lower()
    num = pd.to_numeric(cles.map(table), errors="coerce").astype(float)
    inconnus = sorted(set(serie[num.isna() & serie.notna() & ~cles.isin(tolerees)]))
    return num, inconnus


def regroupement_domaine_travail(valeur):
    if pd.isna(valeur):
        return np.nan
    v = valeur.lower()
    if any(k in v for k in ("admin", "gestion", "financ", "comptab")):
        return "Administration / Gestion / Finance"
    if "santé" in v:
        return "Santé"
    if "techno" in v:
        return "Technologie / informatique"
    if "éducation" in v:
        return "Éducation"
    if "vente" in v or "clientèle" in v:
        return "Vente / Service à la clientèle"
    if "humaines" in v or "social" in v:
        return "Sciences humaines / sociales"
    if "construction" in v:
        return "Construction"
    if "restaur" in v or "hôtel" in v:
        return "Restauration / Hôtellerie"
    return "Autre"


def regroupement_domaine_étude(valeur):
    if pd.isna(valeur):
        return np.nan
    v = valeur.lower()
    if "administration" in v:
        return "Administration / Gestion"
    if "n'ai pas fait" in v:
        return "Sans études postsecondaires"
    return valeur


def regroupement_moyen_transport(valeur):
    if pd.isna(valeur):
        return np.nan
    v = valeur.lower()
    if v.startswith("véhicule"):
        return "Véhicule personnel"
    if v in ("aucun", "je suis à la retraite") or "escalier" in v:
        return "Aucun déplacement"
    return "Alternatif (commun, covoiturage, vélo)"


def regroupement_rare(serie: pd.Series, seuil: int = MIN_EFFECTIF_CATEGORIE) -> pd.Series:
    comptes = serie.value_counts()
    rares = comptes[comptes < seuil].index
    return serie.where(~serie.isin(rares) | serie.isna(), "Autre")


def preparer(df: pd.DataFrame):
    """Retourne (txt, num, qualite) : textes nettoyés, variables numériques, anomalies."""
    qualite = []
    txt = df.copy()
    num = pd.DataFrame(index=df.index)

    ## Correction des fautes de frappe, écriture exacte des modalités, évite les écarts avec les majuscules
    for nom, (source, labels, _) in ORDINALE.items():
        corrigee = correction_fautes(txt[source])
        n_fautes = int((corrigee.ne(txt[source]) & txt[source].notna()).sum())
        if n_fautes:
            detail = "; ".join(f"« {a} » -> « {b} »" for a, b in ALIAS_MODALITÉS.items())
            qualite.append({"type": "faute de frappe corrigée", "variable": source, "detail": detail, "n": n_fautes})
        txt[source] = def_regle(corrigee, labels)

    for nom, (source, labels, debut) in ORDINALE.items():
        col, inconnus = encodage_ordinal(txt[source], labels, debut, NON_ORDONNABLES.get(nom, frozenset()))
        num[nom] = col
        if inconnus:
            qualite.append({"type": "modalité non reconnue", "variable": nom, "detail": "; ".join(inconnus), "n": int(txt[source].isin(inconnus).sum())})
        n_tol = int(txt[source].str.lower().isin(NON_ORDONNABLES.get(nom, set())).sum())
        if n_tol:
            qualite.append({"type": "réponse non ordonnable -> manquante dans l'échelle", "variable": nom, "detail": "; ".join(sorted(NON_ORDONNABLES[nom])), "n": n_tol})

    for nom in LIKERT:
        num[nom] = pd.to_numeric(df[nom], errors="coerce")
        hors = int((~num[nom].dropna().between(1, 5)).sum())
        if hors:
            qualite.append({"type": "valeur hors échelle 1-5", "variable": nom, "detail": "", "n": hors})

    ## Jours au bureau pour les répondants hybrides, la réponse « Variable / selon les besoins » ne peut pas être ordonnée
    jours = df["jours_bureau"].str.extract(r"^(\d) fois")[0].astype(float)
    num["jours_bureau"] = jours.where(df["mode_travail"].eq("Hybride"))

    ## Regroupement de modalités (variables nominales)
    txt["age_groupe"] = pd.cut(num["age"], [0, 2, 3, 6], labels=["18-34 ans", "35-44 ans", "45 ans et +"]).astype("string")
    txt["scolarité_groupe"] = txt["scolarité"].str.lower().map(
        lambda v: np.nan if pd.isna(v) else "Universitaire" if v.startswith("universitaire") else "Secondaire / DEP" if v in ("secondaire", "dep") else "Cégep" if v == "cégep" else "Autre"
    )
    txt["transport_groupe"] = df["transport"].map(regroupement_moyen_transport)
    txt["domaine_travail_groupe"] = regroupement_rare(df["domaine_travail"].map(regroupement_domaine_travail))
    txt["domaine_étude_groupe"] = regroupement_rare(df["domaine_étude"].map(regroupement_domaine_étude))
    txt["rester_dans_secteur"] = df["rester_dans_secteur"].map(
        {"Oui, mais dans un autre rôle": "Oui (autre rôle)", "Je ne sais pas": "Je ne sais pas", "Non, je souhaite changer complètement de secteur": "Non (changer de secteur)"}
    )

    ## Contrôles de cohérence
    non_hybride_repondu = int((df["mode_travail"].ne("Hybride") & df["jours_bureau"].notna()).sum())
    if non_hybride_repondu:
        qualite.append({"type": "incohérence", "variable": "jours_bureau", "detail": "répondu alors que le mode de travail n'est pas « Hybride »", "n": non_hybride_repondu})
    promo_non_oui = int((df["désire_promotion"].ne("Oui") & df["rester_dans_secteur"].notna()).sum())
    if promo_non_oui:
        qualite.append({"type": "incohérence", "variable": "rester_dans_secteur", "detail": "répondu alors que la promotion n'est pas « Oui » (question conditionnelle)", "n": promo_non_oui})
    promo_oui_manquant = int((df["désire_promotion"].eq("Oui") & df["rester_dans_secteur"].isna()).sum())
    if promo_oui_manquant:
        qualite.append({"type": "valeur manquante inattendue", "variable": "rester_dans_secteur", "detail": "promotion « Oui » mais pas de réponse sur le secteur", "n": promo_oui_manquant})
    doublons = int(df.duplicated().sum())
    qualite.append({"type": "lignes identiques", "variable": "(toutes)", "detail": "doublons exacts (hors horodatage)", "n": doublons})
    for col in df.columns:
        m = int(df[col].isna().sum())
        if m:
            qualite.append({"type": "valeur manquante", "variable": col, "detail": f"{100 * m / len(df):.0f} % des réponses", "n": m})
    return txt, num, pd.DataFrame(qualite)


## Statistiques descriptives
def tableau_frequences(txt: pd.DataFrame, colonnes: list[str]) -> pd.DataFrame:
    lignes = []
    for col in colonnes:
        s = txt[col].dropna()
        for modalite, n in s.value_counts().items():
            lignes.append({"variable": col, "modalite": modalite, "n": int(n), "pourcentage": round(100 * n / len(s), 1), "n_repondants": len(s)})
    return pd.DataFrame(lignes)


def descriptives_ordinales(num: pd.DataFrame) -> pd.DataFrame:
    d = num.agg(["count", "mean", "median", "std", "min", "max"]).T
    d.columns = ["n", "moyenne", "médiane", "écart_type", "min", "max"]
    d.insert(0, "libelle", [lib(i) for i in d.index])
    return d.round(2)


## Corrélations
def spearman_paire(x: pd.Series, y: pd.Series) -> dict:
    sub = pd.concat([x, y], axis=1).dropna()
    n = len(sub)
    if n < 10 or sub.iloc[:, 0].nunique() < 2 or sub.iloc[:, 1].nunique() < 2:
        return {"n": n, "rho": np.nan, "p": np.nan, "ic_bas": np.nan, "ic_haut": np.nan}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rho, p = stats.spearmanr(sub.iloc[:, 0], sub.iloc[:, 1])
    z, se = np.arctanh(rho), 1.06 / np.sqrt(n - 3)  ## Approximation de Fieller pour Spearman
    return {"n": n, "rho": rho, "p": p, "ic_bas": np.tanh(z - 1.96 * se), "ic_haut": np.tanh(z + 1.96 * se)}


def correlation_spearman(num: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for a, b in itertools.combinations(ORDRE_VARIABLES_ORDINALE, 2):
        lignes.append({"var_1": a, "var_2": b, **spearman_paire(num[a], num[b])})
    res = pd.DataFrame(lignes)
    res["p_fdr"] = fdr(res["p"])
    res["force"] = res["rho"].map(lambda r: "—" if np.isnan(r) else force_rho(r))
    res["significatif_fdr"] = res["p_fdr"] < ALPHA
    return res.sort_values("p").reset_index(drop=True)


def cramer_v_permutation(a: pd.Series, b: pd.Series, n_perm: int, rng: np.random.Generator) -> dict | None:
    sub = pd.concat([a, b], axis=1).dropna()
    if len(sub) < 20:
        return None
    ca, niv_a = pd.factorize(sub.iloc[:, 0])
    cb, niv_b = pd.factorize(sub.iloc[:, 1])
    ka, kb = len(niv_a), len(niv_b)
    if ka < 2 or kb < 2:
        return None
    n = len(sub)
    obs = np.bincount(ca * kb + cb, minlength=ka * kb).reshape(ka, kb).astype(float)
    attendu = np.outer(obs.sum(1), obs.sum(0)) / n
    chi2 = float(((obs - attendu) ** 2 / attendu).sum())

    ## V de Cramér corrigé du biais
    phi2 = max(0.0, chi2 / n - (ka - 1) * (kb - 1) / (n - 1))
    ka_c, kb_c = ka - (ka - 1) ** 2 / (n - 1), kb - (kb - 1) ** 2 / (n - 1)
    v = float(np.sqrt(phi2 / max(1e-12, min(ka_c - 1, kb_c - 1))))

    ## P-valeur par permutation
    sup = 0
    for _ in range(n_perm):
        t = np.bincount(ca * kb + rng.permutation(cb), minlength=ka * kb).reshape(ka, kb)
        if (((t - attendu) ** 2 / attendu).sum()) >= chi2 - 1e-9:
            sup += 1
    return {
        "n": n,
        "chi2": chi2,
        "ddl": (ka - 1) * (kb - 1),
        "v_cramer": min(v, 1.0),
        "p_perm": (sup + 1) / (n_perm + 1),
        "pct_attendus_inf_5": float((attendu < 5).mean() * 100),
    }


def association_nominales(txt: pd.DataFrame, n_perm: int, rng: np.random.Generator) -> pd.DataFrame:
    lignes = []
    for a, b in itertools.combinations(NOMINALE, 2):
        r = cramer_v_permutation(txt[a], txt[b], n_perm, rng)
        if r is not None:
            lignes.append({"var_1": a, "var_2": b, **r})
    res = pd.DataFrame(lignes)
    res["p_fdr"] = fdr(res["p_perm"])
    res["force"] = res["v_cramer"].map(force_v)
    res["significatif_fdr"] = res["p_fdr"] < ALPHA
    return res.sort_values("p_perm").reset_index(drop=True)


def kruskal_paire(y: pd.Series, g: pd.Series) -> dict | None:
    """Kruskal-Wallis de la variable ordinale y selon les groupes g (groupes de 5 personnes ou plus)."""
    sub = pd.concat([y.rename("y"), g.rename("g")], axis=1).dropna()
    groupes = {nom: v["y"].to_numpy() for nom, v in sub.groupby("g") if len(v) >= MIN_EFFECTIF_GROUPE}
    if len(groupes) < 2:
        return None
    n = sum(len(v) for v in groupes.values())
    try:
        h, p = stats.kruskal(*groupes.values())
    except ValueError:  # Toutes les valeurs sont identiques
        return None
    medianes = {nom: float(np.median(v)) for nom, v in groupes.items()}
    return {
        "n": n,
        "n_groupes": len(groupes),
        "H": h,
        "p": p,
        "epsilon2": h / (n - 1),
        "groupe_mediane_max": max(medianes, key=medianes.get),
        "groupe_mediane_min": min(medianes, key=medianes.get),
        "resume_groupes": " | ".join(f"{nom} : médiane {medianes[nom]:.1f} (n = {len(v)})" for nom, v in groupes.items()),
    }


def kruskal_ordinal_nominal(txt: pd.DataFrame, num: pd.DataFrame) -> pd.DataFrame:
    lignes = []
    for o, nom in itertools.product(ORDRE_VARIABLES_ORDINALE, NOMINALE):
        if (o, nom) in DOUBLE_PAIRE:
            continue
        r = kruskal_paire(num[o], txt[nom])
        if r is not None:
            lignes.append({"variable_ordinale": o, "variable_groupes": nom, **r})
    res = pd.DataFrame(lignes)
    res["p_fdr"] = fdr(res["p"])
    res["force"] = res["epsilon2"].map(force_eps2)
    res["significatif_fdr"] = res["p_fdr"] < ALPHA
    return res.sort_values("p").reset_index(drop=True)


## Hypothèses principales / Plan d'analyse
## Code, libellé, test, variable 1, variable 2
## Spearman             : deux variables ordinales
## Cramer               : deux variables nominales - Test du khi-deux par permutation
## Kruskal              : variable ordinale (variable 1) selon des groupes (variable 2)
## Kruskal_sans_aucun   : idem, sans les personnes qui n'ont aucun déplacement (contrôle)
HYPOTHESES = [
    ("H1", "Âge ↔ ancienneté dans le domaine", "spearman", "age", "ancienneté"),
    ("H2", "Âge ↔ consommation d'alcool", "spearman", "age", "alcool"),
    ("H3", "Âge ↔ consommation de café", "spearman", "age", "café"),
    ("H4", "Âge ↔ niveau de scolarité", "spearman", "age", "scolarité"),
    ("H5", "Niveau de scolarité ↔ ancienneté dans le domaine", "spearman", "scolarité", "ancienneté"),
    ("H6", "Domaine d'études ↔ domaine de travail", "cramer", "domaine_étude_groupe", "domaine_travail_groupe"),
    ("H7", "Jours au bureau (hybrides) ↔ épanouissement", "spearman", "jours_bureau", "épanouissement"),
    ("H7b", "Mode de travail ↔ épanouissement (variante : tous les répondants)", "kruskal", "épanouissement", "mode_travail"),
    ("H8", "Moyen de transport ↔ temps de déplacement", "kruskal", "déplacement", "transport_groupe"),
    ("H8b", "Moyen de transport ↔ temps de déplacement (sans les personnes sans déplacement)", "kruskal_sans_aucun", "déplacement", "transport_groupe"),
    ("H9", "Temps de déplacement ↔ épanouissement", "spearman", "déplacement", "épanouissement"),
    ("H10", "Épanouissement ↔ activités sociales", "spearman", "épanouissement", "social"),
]


def test_hypotheses(txt: pd.DataFrame, num: pd.DataFrame, n_perm: int, rng: np.random.Generator) -> pd.DataFrame:
    """Teste chaque hypothèse avec le test adapté, puis corrige les p-valeurs (FDR) sur toute la famille."""
    lignes = []
    for code, libelle, test, a, b in HYPOTHESES:
        ligne = {"code": code, "hypothese": libelle, "variable_1": a, "variable_2": b, "ic_bas": np.nan, "ic_haut": np.nan, "detail": ""}
        if test == "spearman":
            r = spearman_paire(num[a], num[b])
            effet = r["rho"]
            ligne.update(
                test="Spearman", mesure="rho", n=r["n"], effet=effet, ic_bas=r["ic_bas"], ic_haut=r["ic_haut"], p=r["p"],
                force="—" if np.isnan(effet) else force_rho(effet),
            )
        elif test == "cramer":
            r = cramer_v_permutation(txt[a], txt[b], n_perm, rng) or {}
            effet = r.get("v_cramer", np.nan)
            ligne.update(
                test="Khi-deux (permutation)", mesure="V de Cramér", n=r.get("n", 0), effet=effet, p=r.get("p_perm", np.nan),
                force="—" if np.isnan(effet) else force_v(effet),
                detail=f"{r.get('pct_attendus_inf_5', np.nan):.0f} % des cases ont un effectif attendu < 5",
            )
        else:
            groupes = txt[b]
            if test == "kruskal_sans_aucun":
                groupes = groupes.where(groupes != "Aucun déplacement")
            r = kruskal_paire(num[a], groupes) or {}
            effet = r.get("epsilon2", np.nan)
            ligne.update(
                test="Kruskal-Wallis", mesure="epsilon²", n=r.get("n", 0), effet=effet, p=r.get("p", np.nan),
                force="—" if np.isnan(effet) else force_eps2(effet), detail=r.get("resume_groupes", ""),
            )
        lignes.append(ligne)
    res = pd.DataFrame(lignes)
    res["p_fdr"] = fdr(res["p"])
    res["significatif_brut"] = res["p"] < ALPHA
    res["significatif_fdr"] = res["p_fdr"] < ALPHA
    colonnes = ["code", "hypothese", "test", "mesure", "n", "effet", "ic_bas", "ic_haut", "p", "p_fdr", "significatif_brut", "significatif_fdr", "force", "detail", "variable_1", "variable_2"]
    return res[colonnes]


## Régressions exploratoires
def mco_standardise(num: pd.DataFrame, y: str, xs: list[str]):
    sub = num[[y] + xs].dropna()
    n = len(sub)
    z = (sub - sub.mean()) / sub.std(ddof=1)
    X = np.column_stack([np.ones(n), z[xs].to_numpy()])
    yv = z[y].to_numpy()
    beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
    resid = yv - X @ beta
    ddl = n - X.shape[1]
    sigma2 = resid @ resid / ddl
    se = np.sqrt(np.diag(sigma2 * np.linalg.inv(X.T @ X)))
    t = beta / se
    p = 2 * stats.t.sf(np.abs(t), ddl)
    r2 = 1 - (resid @ resid) / ((yv - yv.mean()) @ (yv - yv.mean()))
    r2_aj = 1 - (1 - r2) * (n - 1) / ddl
    tc = stats.t.ppf(0.975, ddl)
    vif = np.diag(np.linalg.inv(np.corrcoef(z[xs].to_numpy().T)))
    tab = pd.DataFrame(
        {
            "variable": xs,
            "beta_std": beta[1:],
            "erreur_type": se[1:],
            "ic_bas": beta[1:] - tc * se[1:],
            "ic_haut": beta[1:] + tc * se[1:],
            "t": t[1:],
            "p": p[1:],
            "vif": vif,
        }
    )
    f_stat = (r2 / (len(xs))) / ((1 - r2) / ddl)
    meta = {"n": n, "r2": r2, "r2_ajuste": r2_aj, "F": f_stat, "p_F": float(stats.f.sf(f_stat, len(xs), ddl))}
    return tab, meta


## Figures
def configurer_style():
    plt.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "font.family": "sans-serif",
            "font.size": 10,
            "text.color": ENCRE,
            "axes.labelcolor": ENCRE_2,
            "xtick.color": ATTENUE,
            "ytick.color": ENCRE_2,
            "axes.edgecolor": GRILLE,
        }
    )


def style_axe(ax, grille_x=True):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRILLE)
    ax.tick_params(length=0)
    if grille_x:
        ax.xaxis.grid(True, color=GRILLE, linewidth=0.8)
    ax.set_axisbelow(True)


def ordre_par_fréquence(serie: pd.Series) -> list[str]:
    ordre = list(serie.value_counts().index)
    return [o for o in ordre if o != "Autre"] + (["Autre"] if "Autre" in ordre else [])


def barres_h(ax, serie: pd.Series, ordre: list[str], titre: str):
    s = serie.dropna()
    comptes = s.value_counts().reindex(ordre).fillna(0).astype(int)
    y = np.arange(len(comptes))
    ax.barh(y, comptes.values, color=PRINCIPALE, height=0.62)
    ax.set_yticks(y)
    ax.set_yticklabels([textwrap.fill(str(i), 28) for i in comptes.index], fontsize=8.5)
    ax.invert_yaxis()
    marge = max(comptes.max() * 0.015, 0.3)
    for yi, v in zip(y, comptes.values):
        ax.text(v + marge, yi, f"{v} ({100 * v / len(s):.0f} %)", va="center", fontsize=8.5, color=ENCRE_2)
    ax.set_xlim(0, comptes.max() * 1.3)
    ax.set_title(f"{titre}  (n = {len(s)})", loc="left", fontsize=10.5, fontweight="bold", color=ENCRE)
    style_axe(ax)


def légende_likert(ax, ncol=5, etiquettes=None, titre_legende="Score (1 = faible, 5 = élevé)"):
    etiquettes = etiquettes or [str(i + 1) for i in range(len(RAMPE_PRINCIPALE))]
    poignees = [Patch(facecolor=c, edgecolor=ATTENUE if rang == 0 else SURFACE, linewidth=0.9, label=e) for rang, (c, e) in enumerate(zip(RAMPE_PRINCIPALE, etiquettes))]
    ax.legend(handles=poignees, title=titre_legende, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=ncol, frameon=False, fontsize=8.5, title_fontsize=8.5)


def likert_empile(ax, valeurs: pd.Series, groupes: pd.Series | None, ordre: list[str], titre: str, niveaux=(1, 2, 3, 4, 5)):
    """Barres empilées à 100 % : répartition d'une échelle ordinale à 5 niveaux, par groupe."""
    lignes = [("Ensemble", valeurs.dropna())]
    if groupes is not None:
        for g in ordre:
            lignes.append((g, valeurs[groupes == g].dropna()))
    for i, (_, s) in enumerate(lignes):
        gauche = 0.0
        for rang, (niveau, couleur) in enumerate(zip(niveaux, RAMPE_PRINCIPALE)):
            pct = 100 * (s == niveau).sum() / len(s) if len(s) else 0.0
            ax.barh(i, pct, left=gauche, color=couleur, edgecolor=ATTENUE if rang == 0 else SURFACE, linewidth=0.9 if rang == 0 else 1.5, height=0.62)
            if pct >= 8:
                ax.text(gauche + pct / 2, i, f"{pct:.0f}", ha="center", va="center", fontsize=8, color=couleur_texte(couleur))
            gauche += pct
    ax.set_yticks(range(len(lignes)))
    ax.set_yticklabels([f"{textwrap.fill(str(lab), 22)}\n(n = {len(s)})" for lab, s in lignes], fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("% des répondants")
    ax.set_title(titre, loc="left", fontsize=10.5, fontweight="bold", color=ENCRE)
    style_axe(ax, grille_x=False)


def fig_profil(txt, rep: Path):
    fig, axes = plt.subplots(3, 2, figsize=(13, 11))
    barres_h(axes[0, 0], txt["age"], ORDINALE["age"][1], "Tranche d'âge")
    barres_h(axes[0, 1], txt["scolarité"], ORDINALE["scolarité"][1] + ["Autre"], "Plus haut niveau de scolarité")
    barres_h(axes[1, 0], txt["mode_travail"], ORDINALE["niveau_teletravail"][1], "Mode de travail principal")
    barres_h(axes[1, 1], txt["domaine_travail_groupe"], ordre_par_fréquence(txt["domaine_travail_groupe"].dropna()), "Domaine de travail (regroupé)")
    barres_h(axes[2, 0], txt["ancienneté"], ORDINALE["ancienneté"][1], "Ancienneté dans le domaine")
    lié = ORDINALE["travail_lié_au_domaine_étude"][1][::-1]
    barres_h(axes[2, 1], txt["travail_lié_au_domaine_étude"], lié + ["Je n'ai pas de formation spécialisée"], "Travail lié au champ d'études")
    fig.suptitle("Profil des répondants", x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(rep / "01_profil_repondants.png", dpi=150)
    plt.close(fig)


def fig_habitudes(txt, rep: Path):
    fig, axes = plt.subplots(4, 2, figsize=(13, 14))
    titres = {
        "café": "Cafés par jour",
        "alcool": "Consommation d'alcool",
        "sommeil": "Sommeil par nuit",
        "sport": "Activité physique par semaine",
        "social": "Activités sociales par semaine",
        "alimentation": "Habitudes alimentaires (auto-évaluées)",
        "restaurant": "Repas au restaurant par semaine",
        "déplacement": "Temps de déplacement quotidien pour le travail",
    }
    for ax, (nom, titre) in zip(axes.ravel(), titres.items()):
        barres_h(ax, txt[nom], ORDINALE[nom][1], titre)
    fig.suptitle("Habitudes de vie", x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    fig.savefig(rep / "02_habitudes_vie.png", dpi=150)
    plt.close(fig)


##Figure principale

VARIABLES_HABITUDES = ["alcool", "café", "sommeil", "sport", "alimentation", "restaurant", "social"]
VARIABLE_TRAVAIL =["équilibre", "déplacement", "niveau_teletravail", "ancienneté", "age", "scolarité", "travail_lié_au_domaine_étude"]

def ligne_paire(df: pd.DataFrame, a: str, b: str, col_a: str = "var_1", col_b: str = "var_2"):
    """Retrouver la ligne d'un tableau de résultats, quel que soit l'ordre des deux variables"""
    m = ((df[col_a] == a) & (df[col_b] == b)) | ((df[col_a] == b) & (df[col_b] == a))
    return df[m].iloc[0] if m.any() else None

def liens_epanouissement(num: pd.DataFrame) -> pd.DataFrame:
    """Spearman entre l'épanouissement et chaque variable ordinale (Correction FDR sur cette famille)"""
    lignes = []
    for groupe, variables in (("Habitudes de vie", VARIABLES_HABITUDES), ("Travail et Profil", VARIABLE_TRAVAIL)):
        for v in variables:
            lignes.append({"groupe": groupe, "variable": v, **spearman_paire(num[v], num["épanouissement"])})
    res = pd.DataFrame(lignes)
    res["p_fdr"] = fdr(res["p"])
    return res

def seuil_detectable(n: int) -> float:
    """|rho| minimal détectable avec ~80% de la puissance (aplha =5%) pour n personnes"""
    return float(np.tanh((1.96 + 0.8416) * 1.06 / np.sqrt(n - 3)))

def fig_habitudes_vs_epanouissement(res: pd.DataFrame, seuil: float, rep: Path):
    fig, ax = plt.subplots(figsize=(11, 8.6))
    y = 0.0
    étiquettes, positions = [], []
    xmin, xmax = -0.62, 0.62
    ax.axvspan(-seuil, seuil, color=GRILLE, alpha=0.55, zorder=0)
    ax.axvline(0, color=ENCRE_2, linewidth=1)
    for groupe in res["groupe"].unique():
        y += 0.9
        ax.text(xmin, y, groupe.upper(), fontsize=10, fontweight="bold", color=ENCRE_2, va="center")
        for _, r in res [res["groupe"] == groupe].sort_values("rho", ascending=False).iterrows():
            y +=1
            if r["p_fdr"] < ALPHA:
                couleur, fond = PRINCIPALE, PRINCIPALE
            elif r["p"] < ALPHA:
                couleur, fond = PRINCIPALE, CLAIR
            else:
                couleur, fond = ATTENUE, SURFACE
            ax.hlines(y, r["ic_bas"], r["ic_haut"], color=couleur, linewidth=2.2, zorder=2)
            ax.plot(r["rho"], y, "o", markersize=12, markerfacecolor=fond, markeredgecolor=couleur, markeredgewidth=2, zorder=3)
            ax.text(xmax + 0.02, y, f"ρ = {fr(r['rho'])}", va="center", fontsize=10, color=ENCRE)
            étiquettes.append(lib(r["variable"]))
            positions.append(y)
        y += 0.4
    ax.set_yticks(positions)
    ax.set_yticklabels(étiquettes, fontsize=12)
    ax.invert_yaxis()
    ax.set_xlim(xmin, xmax + 0.2)
    ax.set_xticks([-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6])
    ax.set_xticklabels([fr(v, 1) for v in (-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6)])
    ax.set_xlabel("ρ > 0 : plus la variable est élevée, plus la personne est épanouie\nρ < 0 : plus la variable est élevée, moins la personne est épanouie\nρ proche de 0 : aucun lien", fontsize=10)
    ax.text(0, ax.get_ylim()[1] - 0.15, f"Zone grise : lien trop faible\npour être détecté (|ρ| < {fr(seuil)})", ha="center", va="bottom", fontsize=9, color=ENCRE_2)
    poignées = [
        Line2D([], [], marker="o", linestyle="", markersize=11, markerfacecolor=PRINCIPALE, markeredgecolor=PRINCIPALE, label="Lien confirmé (après correction)"),
        Line2D([], [], marker="o", linestyle="", markersize=11, markerfacecolor=CLAIR, markeredgecolor=PRINCIPALE, markeredgewidth=2, label="Tendance à confirmer"),
        Line2D([], [], marker="o", linestyle="", markersize=11, markerfacecolor=SURFACE, markeredgecolor=ATTENUE, markeredgewidth=2, label="Aucun lien détecté"),
    ]
    ax.legend(handles=poignées, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False, fontsize=10)
    style_axe(ax)
    fig.text(0.01, 0.975, "Qu'est-ce qui est lié à l'épanouissement au travail ?", fontsize=15, fontweight="bold", color=ENCRE, va="top")
    fig.text(0.01, 0.94, "Corrélation de Spearman entre l'épanouissement et chaque variable avec un intervalle de confiance à 95%", fontsize=10, color=ENCRE_2, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(rep / "02_habitudes_vs_epanouissement.png", dpi=150)
    plt.close(fig)
    
def barres_pct(ax, étiquettes, pcts, ns, couleurs, titre, résultat, ref=None, ref_libellé="Ensemble"):
    y = np.arange(len(étiquettes))
    ax.barh(y, pcts, color=couleurs, height=0.60)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{textwrap.fill(str(e), 22)}\n(n = {n})" for e, n in zip(étiquettes, ns)], fontsize=10)
    ax.invert_yaxis()
    ax.set_xlim(0, 112)
    ax.set_xticks([0, 25, 50, 75, 100])
    for yi, p in zip(y, pcts):
        ax.text(p + 1.5, yi, f"{p:.0f}%", va="center", fontsize=11, fontweight="bold", color=ENCRE)
    if ref is not None:
        ax.axvline(ref, color=ENCRE_2, linestyle="--", linewidth=2)
    ax.set_title(textwrap.fill(titre, 36), loc="left", fontsize=11, fontweight="bold", color=ENCRE, pad=40)
    ax.text(0, 1.045, résultat, transform=ax.transAxes, fontsize=10, color=ENCRE_2, va="bottom")
    style_axe(ax)

def résultat_kw(r) -> str:
    if r is None:
        return ""
    if r["p_fdr"] < ALPHA:
        return f"Écart net, effet {r['force']} (p ajusté {fmt_p(r['p_fdr'])})"
    return f"Pas d'écart net (p ajusté {fmt_p(r['p_fdr'])})"

def fig_epanouissement_carriere(txt, num, kw: pd.DataFrame, rep: Path):
    """Pourcentage de personnes épanouies (score de 4 ou de 5) selon leur rapport à la carrière"""
    ép = num["épanouissement"]
    questions = [
        ("changement_domaine", "Envisage de changer de domaine ?", ["Non", "Je ne sais pas", "Oui"]),
        ("rester_dans_secteur", "Veut rester dans son secteur ? (parmi ceux qui désirent une promotion)", ["Oui (autre rôle)", "Je ne sais pas", "Non (changer de secteur)"]),
        ("désire_promotion", "Désire une promotion ?", ["Oui", "Je ne sais pas", "Non"]),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.2))
    for ax, (col, titre_q, ordre) in zip(axes, questions):
        pcts, ns = [], []
        for g in ordre :
            s = ép[txt[col] == g].dropna()
            ns.append(len(s))
            pcts.append(100 * (s >=4).mean() if len(s) else 0.0)
        r = ligne_paire(kw, "épanouissement", col, "variable_ordinale", "variable_groupes")
        couleurs = [PRINCIPALE] * len(ordre)
        if r is not None and r ["p_fdr"] < ALPHA:
            couleurs[int(np.argmin(pcts))] = ACCENT
        tous = ép[txt[col].notna()].dropna()
        ref = 100 * (tous >=4).mean()
        barres_pct(ax, ordre, pcts, ns, couleurs, titre_q, résultat_kw(r), ref=ref)
        ax.set_xlabel(f"Pourcentage de personnes épanouies (score 4 ou 5)\nLigne pointillée : ensemble des répondants ({ref:.0f} %)", fontsize=10)
    fig.suptitle("L'épanouissement au travail dépend surtout du rapport à sa carrière", x=0.01, ha="left", fontsize=15, fontweight="bold", color=ENCRE)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(rep / "03_epanouissement_et_carriere.png", dpi=150)
    plt.close(fig)
    
def fig_autres_liens(txt, num, hyp: pd.DataFrame, cv: pd.DataFrame, kw: pd.DataFrame, rep: Path):
    groupes_age = ["18-34 ans", "35-44 ans", "45 ans et +"]
    modes = ["Présentiel", "Hybride", "Télétravail"]
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5))
    
    ## ancienneté de 11 ans et plus selon l'âge
    pcts, ns = [], []
    for g in groupes_age:
        s = num["ancienneté"][txt["age_groupe"]==g].dropna()
        ns.append(len(s))
        pcts.append(100 * (s >=4).mean())
    h1 = hyp[hyp["code"] == "H1"].iloc[0]
    texte = f"Lien {force_rho(h1['effet'])} (ρ = {fr(h1['effet'])}, p ajusté {fmt_p(h1['p_fdr'])})" if h1 ["p_fdr"] < ALPHA else " Aucun lien détecté"
    barres_pct(axes[0], groupes_age, pcts, ns,[PRINCIPALE] * 3, "Plus on est âgé, plus on a de l'ancienneté", texte)
    axes[0].set_xlabel("Pourcentage avec 11 ans ou plus dans le domaine", fontsize=10)
    
    ## Désir de promotion selon l'âge
    pcts, ns = [], []
    for g in groupes_age:
        s = txt["désire_promotion"][txt["age_groupe"] ==g].dropna()
        ns.append(len(s))
        pcts.append(100 * (s == "Oui").mean())
    r = ligne_paire(cv, "age_groupe", "désire_promotion")
    texte = f"Lien {force_v(r['v_cramer'])} (V = {fr(r['v_cramer'])}, p ajusté {fmt_p(r['p_fdr'])})" if r ["p_fdr"] < ALPHA else "Aucun lien détecté"
    barres_pct(axes[1], groupes_age, pcts, ns, [PRINCIPALE] * 3, "Les plus jeunes visent plus souvent une promotion", texte)
    axes[1].set_xlabel("Pourcentage qui désirent une promotion", fontsize=10)
    
    ## Aucun déplacement selon le mode de travail
    pcts, ns = [], []
    for g in modes:
        s = num["déplacement"][txt["mode_travail"] == g].dropna()
        ns.append(len(s))
        pcts.append(100 * (s == 0).mean())
    r = ligne_paire(kw, "déplacement", "mode_travail", "variable_ordinale", "variable_groupes")
    barres_pct(axes[2], modes, pcts, ns, [PRINCIPALE] * 3, "Le télétravail supprime le trajet (attendu)", résultat_kw(r))
    axes[2].set_xlabel("Pourcentage de personnes sans déplacement", fontsize=10)
    
    fig.suptitle("Autres liens observés", x=0.01, ha="left", fontsize=15, fontweight="bold", color=ENCRE)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(rep / "04_autres_liens.png", dpi=150)
    plt.close(fig)
    
## Rapport, le text vit dans le rapport_modele.md, le script ne remplit que les chiffres 

def verdict_spearman(rho: float, p: float, p_fdr: float) -> str:
    if p_fdr < ALPHA:
        sens = "positif" if rho > 0 else "négatif"
        return f"✅ Lien {force_rho(rho)} ({sens})"
    if p < ALPHA:
        return "⚠️ Tendance à confirmer"
    return "❌ Aucun lien détecté"

def verdict_hypothèse(h)-> str:
    if h["code"] == "H8":
        return "⚠️ Lien fort, mais évident: sans déplacement il n'y a pas de moyen de transport! Voir H8b"
    if h["code"] == "H8b":
        return "⛔️ Aucune différence entre l'utilisation d'un véhicule personnel et du transpsort alternatif"
    if h["p_fdr"] >= ALPHA:
        return "⛔️ Aucun lien détecté"
    sens = ""
    if h["test"] == "Spearman":
        sens = " " + ("positif" if h["effet"] > 0 else "négatif")
    return f"✅ Lien {h['force']}{sens}"

def tableau_markdown(entêtes: list[str], lignes: list[list[str]]) -> str:
    sortie = ["| " + " | ".join(entêtes) + " |", "|" + "---|" * len(entêtes)]
    sortie += ["| " + " | ".join(str(c) for c in ligne) + " |" for ligne in lignes]
    return "\n".join(sortie)


def ecrire_rapport(rep: Path, n_total: int, nb_doublons: int, res_ép: pd.DataFrame, seuil: float, hyp: pd.DataFrame, kw: pd.DataFrame, cv: pd.DataFrame, num: pd.DataFrame, txt: pd.DataFrame, tests: dict):
    """Remplit le modèle `rapport modele.md` avec les résultats. Le texte se modifie dans le modèle, pas ici."""
    n_ép = int(num["épanouissement"].notna().sum())

    def pct_ép(col, valeur):
        s = num["épanouissement"][txt[col] == valeur].dropna()
        return (100 * (s >= 4).mean(), len(s)) if len(s) else (np.nan, 0)
    pct_chg_oui, n_chg_oui = pct_ép("changement_domaine", "Oui")
    pct_chg_non, n_chg_non = pct_ép("changement_domaine", "Non")
    pct_sect_non, n_sect_non = pct_ép("rester_dans_secteur", "Non (changer de secteur)")
    pct_sect_oui, n_sect_oui = pct_ép("rester_dans_secteur", "Oui (autre rôle)")
    r_chg = ligne_paire(kw, "épanouissement", "changement_domaine", "variable_ordinale", "variable_groupes")
    r_sect = ligne_paire(kw, "épanouissement", "rester_dans_secteur", "variable_ordinale", "variable_groupes")
    h1 = hyp[hyp["code"] == "H1"].iloc[0]
    éq = res_ép[res_ép["variable"] == "équilibre"].iloc[0]

    # Phrases dont le sens dépend des résultats
    hab = res_ép[res_ép["variable"].isin(["alcool", "café", "sommeil", "sport", "alimentation"])]
    liées = [lib(v) for v, p in zip(hab["variable"], hab["p_fdr"]) if p < ALPHA]
    if liées:
        point_habitudes = f"**Parmi les habitudes de vie, seules {', '.join(liées)} sont liées à l'épanouissement** ; les autres (alcool, café, sommeil, sport, alimentation) ne le sont pas toutes."
    else:
        point_habitudes = "**Les habitudes de vie n'expliquent pas l'épanouissement au travail.** Ni l'alcool, ni le café, ni le sommeil, ni le sport, ni l'alimentation ne sont liés à l'épanouissement dans ce sondage."
    point_équilibre = (
        f"**L'équilibre travail / vie personnelle** va de pair avec l'épanouissement (ρ = {fr(éq['rho'])}), mais ce lien reste modeste"
        + (" et n'est pas confirmé après correction des tests multiples." if éq["p_fdr"] >= ALPHA else ".")
    )
    phrase_répondants = (
        f"{n_total} personnes ont répondu" + (f" ({n_ép} à la question sur l'épanouissement)." if n_ép != n_total else ".")
        + (f" {nb_doublons} ligne(s) identique(s) à une autre, conservée(s)." if nb_doublons else "")
    )

    # Tableaux
    tableau_liens = tableau_markdown(
        ["Variable", "Catégorie", "Force du lien (ρ)", "Verdict"],
        [[lib(r["variable"]), r["groupe"], fr(r["rho"]), verdict_spearman(r["rho"], r["p"], r["p_fdr"])]
         for _, r in res_ép.sort_values(["groupe", "p"], ascending=[False, True]).iterrows()],
    )
    tableau_hypothèses = tableau_markdown(
        ["Code", "Hypothèse", "n", "Mesure", "Verdict"],
        [[h["code"], h["hypothese"], int(h["n"]), f"{h['mesure']} = {fr(h['effet'])}", verdict_hypothèse(h)] for _, h in hyp.iterrows()],
    )

    valeurs = {
        "n_total": n_total, "n_ep": n_ép, "seuil": fr(seuil), "total_tests": tests["total"],
        "phrase_repondants": phrase_répondants, "point_habitudes": point_habitudes, "point_equilibre": point_équilibre,
        "pct_chg_oui": f"{pct_chg_oui:.0f}", "pct_chg_non": f"{pct_chg_non:.0f}", "n_chg_oui": n_chg_oui, "n_chg_non": n_chg_non,
        "pct_sect_non": f"{pct_sect_non:.0f}", "pct_sect_oui": f"{pct_sect_oui:.0f}", "n_sect_non": n_sect_non, "n_sect_oui": n_sect_oui,
        "force_chg": r_chg["force"], "p_chg": fmt_p(r_chg["p_fdr"]), "force_sect": r_sect["force"], "p_sect": fmt_p(r_sect["p_fdr"]),
        "rho_h1": fr(h1["effet"]), "tableau_liens": tableau_liens, "tableau_hypotheses": tableau_hypothèses,
    }
    modèle = (Path(__file__).parent / "rapport modele.md").read_text(encoding="utf-8")
    (rep / "rapport.md").write_text(modèle.format_map(valeurs), encoding="utf-8")


## Programme principal


def titre(texte: str):
    print("\n" + "=" * 78 + f"\n{texte}\n" + "=" * 78)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--csv", default=str(Path(__file__).parent / "Data_Sondage.csv"), help="chemin du CSV du sondage")
    parser.add_argument("--sortie", default=str(Path(__file__).parent / "outputs"), help="dossier de sortie (rapport.md, figures/ et annexes/)")
    parser.add_argument("--perm", type=int, default=5000, help="nombre de permutations pour les tests du V de Cramér")
    args = parser.parse_args()

    base = Path(args.sortie)
    rep_fig, rep_ann = base / "figures", base / "annexes"
    rep_fig.mkdir(parents=True, exist_ok=True)
    rep_ann.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    configurer_style()

    titre("1. Chargement et nettoyage")
    df = charger(Path(args.csv))
    txt, num, qualité = preparer(df)
    nb_doublons = int(df.duplicated().sum())
    print(f"{len(df)} répondants, {df.shape[1]} variables retenues.")
    qualité.to_csv(rep_ann / "qualite_donnees.csv", index=False, encoding="utf-8-sig")

    titre("2. Descriptif")
    sources = {source for source, _, _ in ORDINALE.values()}
    tableau_frequences(txt, sorted(sources | set(NOMINALE) | set(LIKERT))).to_csv(rep_ann / "frequences.csv", index=False, encoding="utf-8-sig")
    descriptives_ordinales(num).to_csv(rep_ann / "descriptives_ordinales.csv", encoding="utf-8-sig")

    titre("3. Tests exhaustifs (annexes)")
    sp = correlation_spearman(num)
    sp.to_csv(rep_ann / "spearman_paires.csv", index=False, encoding="utf-8-sig")
    cv = association_nominales(txt, args.perm, rng)
    cv.to_csv(rep_ann / "cramer_v_paires.csv", index=False, encoding="utf-8-sig")
    kw = kruskal_ordinal_nominal(txt, num)
    kw.to_csv(rep_ann / "kruskal_resultats.csv", index=False, encoding="utf-8-sig")
    print(f"Spearman : {len(sp)} paires | Cramér : {len(cv)} paires | Kruskal-Wallis : {len(kw)} tests")

    titre("4. Hypothèses principales")
    hyp = test_hypotheses(txt, num, args.perm, rng)
    hyp.to_csv(rep_ann / "hypotheses_principales.csv", index=False, encoding="utf-8-sig")
    print(hyp[["code", "hypothese", "n", "effet", "p_fdr", "force"]].round(3).to_string(index=False))

    titre("5. Régressions exploratoires (annexes)")
    modèles = {
        "épanouissement": ["équilibre", "sommeil", "sport", "social", "alimentation", "déplacement", "niveau_teletravail", "ancienneté", "age"],
        "équilibre": ["sommeil", "sport", "social", "alimentation", "déplacement", "niveau_teletravail", "ancienneté", "age"],
    }
    for cible, prédicteurs in modèles.items():
        tab, meta = mco_standardise(num, cible, prédicteurs)
        nom_fichier = {"épanouissement": "epanouissement", "équilibre": "equilibre"}[cible]
        tab.to_csv(rep_ann / f"regression_{nom_fichier}.csv", index=False, encoding="utf-8-sig")
        print(f"{lib(cible)} : n = {meta['n']}, R² ajusté = {meta['r2_ajuste']:.3f}")

    titre("6. Figures et rapport")
    res_ép = liens_epanouissement(num)
    res_ép.to_csv(rep_ann / "liens_avec_epanouissement.csv", index=False, encoding="utf-8-sig")
    seuil = seuil_detectable(int(num["épanouissement"].notna().sum()))
    fig_profil(txt, rep_fig)
    fig_habitudes_vs_epanouissement(res_ép, seuil, rep_fig)
    fig_epanouissement_carriere(txt, num, kw, rep_fig)
    fig_autres_liens(txt, num, hyp, cv, kw, rep_fig)
    fig_habitudes(txt, rep_ann)
    tests = {"total": len(sp) + len(cv) + len(kw) + len(hyp)}
    ecrire_rapport(base, len(df), nb_doublons, res_ép, seuil, hyp, kw, cv, num, txt, tests)
    print(f"\nTerminé. Rapport -> {base / 'rapport.md'} | Figures -> {rep_fig} | Annexes -> {rep_ann}")


if __name__ == "__main__":
    main()