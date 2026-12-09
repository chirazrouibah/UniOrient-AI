"""
RCR - Etape 4 : raisonnement par logique floue (systeme de type Mamdani).

Objectif : un etudiant choisit UNE SEULE specialite ; les professeurs saisissent ses 3 notes ;
le systeme calcule le DEGRE D'ADEQUATION (0 a 100) pour chacune des 3 specialites (IA, GL, CYS)
en tenant compte (1) de ses notes ET (2) de sa preference (specialite choisie), puis affiche
la specialite la plus adaptee.

Meme principe que l'Exercice 4 du TD4 (ventilateur) : fonctions d'appartenance TRIANGULAIRES
notees [a b c], operateur ET = minimum, regles floues SI ... ET ... ALORS ..., puis
defuzzification par centre de gravite.

Chaine de traitement (identique pour chaque specialite) :
    1. Fuzzification   : valeur nette -> degres d'appartenance (faible/moyen/eleve)
    2. Inference       : 27 regles floues  SI p est A ET s est B ET interet est C ALORS adequation est D
                         (ET = minimum, une regle par combinaison des 3 variables)
    3. Agregation      : union (maximum) des sorties tronquees de toutes les regles
    4. Defuzzification : centre de gravite (centroide) -> degre d'adequation net

La PREFERENCE (specialite choisie) est la 3e variable d'entree (« interet ») :
    - specialite choisie par l'etudiant      -> interet = 1   (eleve)
    - specialites non choisies               -> interet = 0.5 (moyen : aucune preference exprimee)

DECISION (fondee sur les deux matieres requises par chaque specialite) :
    Chaque specialite exige deux matieres (IA : algorithmique + mathematiques ; GL : programmation
    + algorithmique ; CYS : algorithmique + programmation). L'etudiant choisit UNE specialite.
    L'ACCES est decide par une REGLE FLOUE (operateurs de Zadeh du cours : NON = 1 - mu, ET = min) :
          R_acces : SI note1 est NON faible  ET  note2 est NON faible  ALORS acces
          degre d'acces = min(1 - mu_faible(note1), 1 - mu_faible(note2))
    Comme mu_faible vaut 0 a partir de 10/20, l'acces est totalement vrai (degre = 1) exactement
    quand les deux notes requises sont >= 10 ; en dessous le degre baisse graduellement
    (ex. 9/20 -> 0,9) mais l'acces n'est pas accorde.
    - Une note requise manque -> AUCUN resultat (`en_attente`), ce n'est pas un refus.
    - Degre d'acces = 1 -> ACCEPTE dans sa specialite (`confirme`), meme s'il est meilleur dans une
      autre : le choix est respecte des que les conditions sont remplies.
    - Sinon (degre d'acces < 1, y compris toutes notes < 10) -> REFUSE pour ce choix : on propose la
      specialite la plus adaptee d'apres les notes seules (`oriente`) : parmi les autres
      specialites, on prefere celles dont le degre d'acces vaut 1, puis on prend la plus forte
      selon l'adequation floue (Mamdani, 27 regles) calculee avec le MEME interet (1) pour toutes.
    Le systeme de Mamdani (notes + interet) fournit le degre d'adequation et le classement.

Aucune bibliotheque externe : Python standard uniquement (explicable en seance de validation).
"""
from __future__ import annotations

import unicodedata

# ---------------------------------------------------------------------------
# 1. Specialites et variables d'entree
# ---------------------------------------------------------------------------
# Chaque specialite utilise 3 variables d'entree :
#   - une note PRINCIPALE (poids fort dans les regles),
#   - une note SECONDAIRE,
#   - l'interet de l'etudiant pour la specialite.
SPECIALITES = {
    "IA": {
        "label": "Intelligence Artificielle",
        "principale": "algo",
        "secondaire": "maths",
    },
    "GL": {
        "label": "Génie Logiciel",
        "principale": "prog",
        "secondaire": "algo",
    },
    "CYS": {
        "label": "Cybersécurité",
        "principale": "algo",
        "secondaire": "prog",
    },
}

NOMS_VARIABLES = {
    "algo": "niveau en algorithmique",
    "prog": "niveau en programmation",
    "maths": "niveau en mathématiques",
    "interet": "intérêt pour la spécialité",
}

# Correspondance avec les modules saisis par les professeurs (base de donnees)
MODULE_VERS_VARIABLE = {
    "algorithmique": "algo",
    "programmation": "prog",
    "mathematiques": "maths",
}


# ---------------------------------------------------------------------------
# 2. Fonctions d'appartenance
# ---------------------------------------------------------------------------
def triangle(a: float, b: float, c: float):
    """
    Fonction d'appartenance triangulaire [a b c] : 0 en a, 1 en b, 0 en c.
    Si a == b (ou b == c), c'est un triangle rectangle : l'appartenance vaut 1 sur ce bord.
    """

    def mu(x: float) -> float:
        if x < a or x > c:
            return 0.0
        if x == b:
            return 1.0
        if x < b:
            return (x - a) / (b - a)
        return (c - x) / (c - b)

    return mu


# Toutes les fonctions sont TRIANGULAIRES [a b c] (comme dans le TD4) :
#   mu = 0 en a, 1 en b, 0 en c. Aux bords de l'univers on utilise un triangle rectangle
#   ([0 0 10] ou [10 20 20]) pour que les valeurs extremes aient une appartenance de 1.
#
# Notes (univers [0, 20]) : partition triangulaire uniforme (la somme des mu vaut 1)
PARAMS_NOTE = {
    "faible": (0, 0, 10),
    "moyen": (0, 10, 20),
    "eleve": (10, 20, 20),
}
# Interet (univers [0, 1]) : case cochee = 1, non cochee = 0
PARAMS_INTERET = {
    "faible": (0, 0, 0.5),
    "moyen": (0, 0.5, 1),
    "eleve": (0.5, 1, 1),
}
# Sortie : degre d'adequation (univers [0, 100])
# Sommets (centres de gravite approximatifs) : 10, 40, 65, 90
PARAMS_SORTIE = {
    "faible": (0, 0, 30),
    "moyenne": (20, 40, 60),
    "bonne": (45, 65, 85),
    "excellente": (70, 100, 100),
}


def _construire(params: dict) -> dict:
    return {nom: triangle(*p) for nom, p in params.items()}


ENSEMBLES_NOTE = _construire(PARAMS_NOTE)
ENSEMBLES_INTERET = _construire(PARAMS_INTERET)
ENSEMBLES_SORTIE = _construire(PARAMS_SORTIE)

UNIVERS_ENTREE = {"algo": (0, 20), "prog": (0, 20), "maths": (0, 20), "interet": (0, 1)}
UNIVERS_SORTIE = (0, 100)
PAS_DEFUZZ = 0.5

# Preference de l'etudiant (variable d'entree « interet », univers [0, 1])
INTERET_CHOISI = 1.0   # la specialite choisie
INTERET_NEUTRE = 0.5   # les autres : aucune preference exprimee
# Note minimale exigee dans CHACUNE des deux matieres requises par la specialite choisie.
SEUIL_NOTE = 10.0
# Deux specialites dont les aptitudes different de moins de TOLERANCE_EX_AEQUO points sont
# considerees comme equivalentes (ex aequo) lors de l'orientation d'apres les notes.
TOLERANCE_EX_AEQUO = 0.5

MODULE_NOMS = {"algo": "Algorithmique", "prog": "Programmation", "maths": "Mathématiques"}

# ---------------------------------------------------------------------------
# 3. Base de regles floues (27 regles par specialite : 3 x 3 x 3)
# ---------------------------------------------------------------------------
# Cle : (niveau note principale, niveau note secondaire, niveau interet) -> adequation
# Principe : la note principale pese le plus, puis l'interet, puis la note secondaire.
# Un fort interet compense partiellement des notes moyennes ; un faible interet
# plafonne l'adequation sans la supprimer (la decision finale reste a l'etudiant).
F, M, E = "faible", "moyen", "eleve"
BASE_REGLES = {
    # --- note principale FAIBLE
    (F, F, F): "faible",     (F, F, M): "faible",      (F, F, E): "moyenne",
    (F, M, F): "faible",     (F, M, M): "moyenne",     (F, M, E): "moyenne",
    (F, E, F): "moyenne",    (F, E, M): "moyenne",     (F, E, E): "moyenne",
    # --- note principale MOYENNE
    (M, F, F): "faible",     (M, F, M): "moyenne",     (M, F, E): "moyenne",
    (M, M, F): "moyenne",    (M, M, M): "moyenne",     (M, M, E): "bonne",
    (M, E, F): "moyenne",    (M, E, M): "bonne",       (M, E, E): "bonne",
    # --- note principale ELEVEE
    (E, F, F): "moyenne",    (E, F, M): "bonne",       (E, F, E): "bonne",
    (E, M, F): "moyenne",    (E, M, M): "bonne",       (E, M, E): "excellente",
    (E, E, F): "bonne",      (E, E, M): "excellente",  (E, E, E): "excellente",
}


def regles_pour(code: str) -> list[dict]:
    """Liste des 27 regles floues de la specialite `code` (R1..R27)."""
    spec = SPECIALITES[code]
    liste = []
    for numero, ((p, s, i), sortie) in enumerate(BASE_REGLES.items(), start=1):
        liste.append(
            {
                "id": f"R{numero}",
                "p": p,
                "s": s,
                "i": i,
                "sortie": sortie,
                "texte": (
                    f"SI {NOMS_VARIABLES[spec['principale']]} est {p} "
                    f"ET {NOMS_VARIABLES[spec['secondaire']]} est {s} "
                    f"ET {NOMS_VARIABLES['interet']} est {i} "
                    f"ALORS adéquation {code} est {sortie}"
                ),
            }
        )
    return liste


# ---------------------------------------------------------------------------
# 4. Moteur d'inference
# ---------------------------------------------------------------------------
def fuzzifier(valeur: float, ensembles: dict) -> dict:
    """Valeur nette -> {ensemble: degre d'appartenance}."""
    return {nom: round(mu(valeur), 4) for nom, mu in ensembles.items()}


def defuzzifier(agregation: list):
    """Centre de gravite : sum(x * mu(x)) / sum(mu(x))."""
    surface = sum(mu for _, mu in agregation)
    if surface == 0:
        return None
    return sum(x * mu for x, mu in agregation) / surface


def interpreter(degre: float) -> str:
    """Traduit le degre net en phrase (seuils = milieux des sommets 10 / 40 / 65 / 90)."""
    if degre >= 77.5:
        return "Très bonne adéquation"
    if degre >= 52.5:
        return "Bonne adéquation"
    if degre >= 25:
        return "Adéquation moyenne"
    return "Faible adéquation"


def etiquette_dominante(degre: float) -> str:
    """Ensemble flou de sortie dont l'appartenance est maximale en `degre`."""
    return max(ENSEMBLES_SORTIE, key=lambda nom: ENSEMBLES_SORTIE[nom](degre))


def evaluer_specialite(code: str, notes: dict, interet, avec_courbe: bool = False) -> dict:
    """
    Evalue l'adequation d'un etudiant pour la specialite `code`.

    notes   : {"algo": float|None, "prog": float|None, "maths": float|None}
    interet : nombre entre 0 et 1 (1 = specialite choisie, 0.5 = non choisie) ; None = inconnu
    avec_courbe : ajoute la courbe d'agregation (pour les graphiques dynamiques du front)
    """
    spec = SPECIALITES[code]
    var_p, var_s = spec["principale"], spec["secondaire"]
    entrees = {
        var_p: notes.get(var_p),
        var_s: notes.get(var_s),
        "interet": None if interet is None else float(interet),
    }

    resultat = {
        "code": code,
        "label": spec["label"],
        "entrees": entrees,
        "variables_utilisees": [var_p, var_s, "interet"],
    }

    # Information manquante : meme convention que la logique classique
    # (pas de conclusion, ce n'est PAS un refus).
    manquantes = [NOMS_VARIABLES[v] for v, x in entrees.items() if x is None]
    if manquantes:
        resultat.update(
            statut="donnees_insuffisantes",
            degre=None,
            interpretation="Données insuffisantes",
            etiquette=None,
            manquantes=manquantes,
            regles_activees=[],
            fuzzification={},
        )
        return resultat

    # Controle des bornes
    for var, valeur in entrees.items():
        bas, haut = UNIVERS_ENTREE[var]
        if not bas <= valeur <= haut:
            raise ValueError(f"{var} = {valeur} hors de l'intervalle [{bas}, {haut}]")

    # 1. Fuzzification
    fuzz = {
        var_p: fuzzifier(entrees[var_p], ENSEMBLES_NOTE),
        var_s: fuzzifier(entrees[var_s], ENSEMBLES_NOTE),
        "interet": fuzzifier(entrees["interet"], ENSEMBLES_INTERET),
    }

    # 2. Inference : force de chaque regle = min des 3 appartenances (operateur ET)
    activees = []
    for regle in regles_pour(code):
        force = min(fuzz[var_p][regle["p"]], fuzz[var_s][regle["s"]], fuzz["interet"][regle["i"]])
        if force > 0:
            activees.append({**regle, "force": round(force, 4)})
    activees.sort(key=lambda r: r["force"], reverse=True)

    # 3. Agregation : maximum des sorties tronquees  min(force, mu_sortie(x))
    bas, haut = UNIVERS_SORTIE
    n = int((haut - bas) / PAS_DEFUZZ) + 1
    agregation = []
    for k in range(n):
        x = bas + k * PAS_DEFUZZ
        mu = max(
            (min(r["force"], ENSEMBLES_SORTIE[r["sortie"]](x)) for r in activees),
            default=0.0,
        )
        agregation.append((x, mu))

    # 4. Defuzzification (centroide)
    degre = defuzzifier(agregation)

    resultat.update(
        statut="ok",
        degre=round(degre, 2),
        interpretation=interpreter(degre),
        etiquette=etiquette_dominante(degre),
        regles_activees=activees,
        fuzzification=fuzz,
    )
    if avec_courbe:
        # Forme floue agregee (pas de 1) + centre de gravite : tracees par l'interface
        resultat["agregation"] = [[x, round(mu, 4)] for x, mu in agregation if x == int(x)]
        resultat["centroide"] = round(degre, 2)
    return resultat


# ---------------------------------------------------------------------------
# 5. Fonctions de haut niveau (utilisees par l'API et par les tests)
# ---------------------------------------------------------------------------
def _sans_accent(texte: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn"
    ).lower().strip()


def notes_depuis_modules(modules: dict) -> dict:
    """
    Convertit {"Mathématiques": 14, "Algorithmique": None, ...} (noms de la base)
    en {"maths": 14.0, "algo": None, "prog": None}.
    """
    notes = {"algo": None, "prog": None, "maths": None}
    for nom, valeur in modules.items():
        var = MODULE_VERS_VARIABLE.get(_sans_accent(nom))
        if var is not None and valeur is not None:
            notes[var] = float(valeur)
    return notes


def _normaliser_choix(choix):
    """Accepte None, un code, ou une liste de codes ; refuse plus d'une specialite."""
    if choix is None:
        return None
    codes = [choix] if isinstance(choix, str) else list(choix)
    codes = list(dict.fromkeys("CYS" if c.upper() == "CS" else c.upper() for c in codes))
    if len(codes) > 1:
        raise ValueError("Un étudiant ne peut choisir qu'une seule spécialité.")
    if codes and codes[0] not in SPECIALITES:
        raise ValueError(f"Spécialité inconnue : {codes[0]}")
    return codes[0] if codes else None


def matieres_requises(code: str) -> tuple:
    """Les deux matieres exigees par la specialite : (principale, secondaire)."""
    return SPECIALITES[code]["principale"], SPECIALITES[code]["secondaire"]


def _manquantes(code: str, notes: dict) -> list:
    return [MODULE_NOMS[v] for v in matieres_requises(code) if notes.get(v) is None]


def degre_acces(code: str, notes: dict):
    """
    Regle floue d'acces : SI note1 est NON faible ET note2 est NON faible ALORS acces.
    NON = complement (1 - mu), ET = minimum (operateurs de Zadeh vus en cours).
    Renvoie None si une note requise manque, sinon le detail du calcul.
    """
    requises = matieres_requises(code)
    valeurs = [notes.get(v) for v in requises]
    if any(v is None for v in valeurs):
        return None
    mu_faible = [ENSEMBLES_NOTE["faible"](v) for v in valeurs]
    non_faible = [1.0 - m for m in mu_faible]          # NON : complement (valeurs exactes)
    return {
        "requises": [MODULE_NOMS[v] for v in requises],
        "notes": valeurs,
        "mu_faible": [round(m, 4) for m in mu_faible],
        "mu_non_faible": [round(m, 4) for m in non_faible],
        "degre": min(non_faible),                      # ET : minimum
    }


def _conditions_remplies(code: str, notes: dict):
    """True si l'acces est totalement vrai (degre = 1), False sinon, None si une note manque."""
    acces = degre_acces(code, notes)
    return None if acces is None else acces["degre"] >= 1.0


def _message_decision(statut, choix, rec, d_rec, manquantes, apt_rec=None, ex_aequo=None,
                      suffisant=False, notes=None) -> str:
    """Message detaille (admin). La version courte pour l'etudiant est dans app/etudiant.py."""
    lab = lambda c: SPECIALITES[c]["label"]
    if statut == "aucun_choix":
        return "Choisis d'abord ta spécialité."
    if statut == "en_attente":
        return ("Note requise manquante : " + ", ".join(manquantes) + ". Aucun résultat n'est généré "
                "tant que ces notes ne sont pas saisies (ce n'est pas un refus).")
    mats = " et ".join(MODULE_NOMS[v] for v in matieres_requises(choix))
    da = round(degre_acces(choix, notes)["degre"], 4)
    if statut == "confirme":
        return (f"Règle d'accès : NON faible({mats}) → degré d'accès {da:g} : accepté en {lab(choix)}, "
                f"même si d'autres spécialités conviennent mieux. Adéquation (notes + préférence) : "
                f"{d_rec:.1f}/100 ({interpreter(d_rec).lower()}).")
    msg = (f"Règle d'accès : degré d'accès {da:g} < 1 pour {lab(choix)} ({mats} : une note est < "
           f"{SEUIL_NOTE:g}) : refusé pour ce choix. ")
    if rec is None:
        msg += ("Les autres spécialités ne se distinguent pas d'après les notes (niveaux équivalents) : "
                "pas de recommandation.")
    else:
        msg += (f"D'après les notes seules, la spécialité la plus adaptée est {lab(rec)} "
                f"({apt_rec:.1f}/100).")
        if ex_aequo and len(ex_aequo) > 1:
            msg += " Niveaux équivalents dans : " + ", ".join(lab(c) for c in ex_aequo) + "."
    if not suffisant:
        msg += " Les notes restent sous 10 dans les matières requises : une remise à niveau est conseillée."
    return msg


def evaluer_etudiant(notes: dict, choix=None, avec_courbes: bool = False) -> dict:
    """
    Evalue un etudiant qui a choisi UNE specialite.

    notes  : {"algo": float|None, "prog": float|None, "maths": float|None}
    choix  : code de la specialite choisie ("IA", "GL", "CYS") ; une liste d'un seul code est
             acceptee ("CS" = alias de "CYS") ; plusieurs codes -> ValueError

    Chaque evaluation contient :
      degre      : adequation avec la preference (choisie = 1, non choisie = 0.5)
      aptitude   : adequation avec le meme interet (1) pour tous = comparaison sur les notes seules
      matieres   : les deux matieres requises, leurs notes et si elles sont toutes >= 10

    Decision (voir l'en-tete du module) : aucun_choix | en_attente | confirme | oriente
    """
    choix = _normaliser_choix(choix)
    evaluations = []
    for code in SPECIALITES:
        interet = INTERET_CHOISI if code == choix else INTERET_NEUTRE
        ev = evaluer_specialite(code, notes, interet, avec_courbe=avec_courbes)
        ev["choisie"] = code == choix
        if ev["statut"] == "ok":
            if interet != INTERET_CHOISI:
                # Score, interprétation, règles et fuzzification affichés = comparaison sur les notes
                # seules (intérêt égal pour toutes), c'est exactement ce que le classement utilise.
                comparaison = evaluer_specialite(code, notes, INTERET_CHOISI, avec_courbe=avec_courbes)
                ev["degre_avec_preference"] = ev["degre"]
                for cle in ("degre", "interpretation", "etiquette", "regles_activees", "fuzzification"):
                    ev[cle] = comparaison[cle]
                if avec_courbes:
                    for cle in ("agregation", "centroide"):
                        ev[cle] = comparaison[cle]
            ev["aptitude"] = ev["degre"]
        else:
            ev["aptitude"] = None
        acces = degre_acces(code, notes)
        ev["matieres"] = {
            "requises": [MODULE_NOMS[v] for v in matieres_requises(code)],
            "notes": [notes.get(v) for v in matieres_requises(code)],
            "mu_non_faible": acces["mu_non_faible"] if acces else None,
            "degre_acces": round(acces["degre"], 4) if acces else None,
            "conditions_remplies": _conditions_remplies(code, notes),
        }
        evaluations.append(ev)
    ordre = sorted((e for e in evaluations if e["aptitude"] is not None),
                   key=lambda e: e["aptitude"], reverse=True)
    for rang, e in enumerate(ordre, start=1):
        e["rang"] = rang

    recommandee = d_rec = apt_rec = None
    ex_aequo, manquantes, suffisant = [], [], False
    manquantes_alternatives = False
    if choix is None:
        statut = "aucun_choix"
    elif _manquantes(choix, notes):
        statut, manquantes = "en_attente", _manquantes(choix, notes)
    elif _conditions_remplies(choix, notes):
        # Notes requises >= 10 : accepte, meme si une autre specialite est meilleure
        statut, recommandee, suffisant = "confirme", choix, True
        d_rec = apt_rec = next(e["aptitude"] for e in evaluations if e["code"] == choix)
    else:
        # Refus pour ce choix -> specialite la plus adaptee d'apres les notes seules
        autres = [e for e in evaluations if e["code"] != choix]
        manquantes = sorted({m for e in autres for m in _manquantes(e["code"], notes)},
                            key=list(MODULE_NOMS.values()).index)
        if manquantes:
            statut = "en_attente"          # impossible de comparer sans toutes les notes requises
            manquantes_alternatives = True
        else:
            statut = "oriente"
            accessibles = [e for e in autres if e["matieres"]["conditions_remplies"]]
            suffisant = bool(accessibles)
            pool = sorted(accessibles or autres, key=lambda e: e["aptitude"], reverse=True)
            top = pool[0]["aptitude"]
            ex_aequo = [e["code"] for e in pool if e["aptitude"] >= top - TOLERANCE_EX_AEQUO]
            apt_rec = top
            # Egalite entre des specialites non accessibles : les notes n'en distinguent aucune
            if len(ex_aequo) > 1 and not suffisant:
                recommandee = None
            else:
                recommandee, d_rec = ex_aequo[0], top

    decision = {
        "statut": statut,
        "choix": choix,
        "recommandee": recommandee,
        "label_recommandee": SPECIALITES[recommandee]["label"] if recommandee else None,
        "degre_recommandee": d_rec,
        "aptitude_recommandee": apt_rec,
        "ex_aequo": ex_aequo,
        "niveau_suffisant": suffisant,
        "seuil_note": SEUIL_NOTE,
        "degre_acces_choix": round((degre_acces(choix, notes) or {}).get("degre", 0), 4) if choix and not _manquantes(choix, notes) else None,
        "manquantes": manquantes if statut == "en_attente" else [],
        "manquantes_alternatives": manquantes_alternatives,
        "message": _message_decision(statut, choix, recommandee, d_rec, manquantes, apt_rec,
                                     ex_aequo, suffisant, notes),
    }
    return {
        "notes": notes,
        "choix": choix,
        "interets": [choix] if choix else [],     # compatibilite avec l'ancien format
        "evaluations": evaluations,
        "decision": decision,
        "meilleure_specialite": recommandee,
        "meilleures_specialites": [recommandee] if recommandee else [],
    }


def courbes_appartenance() -> dict:
    """Points des fonctions d'appartenance (pour tracer les graphiques du rapport)."""

    def echantillon(ensembles, bas, haut, pas):
        n = int(round((haut - bas) / pas)) + 1
        xs = [bas + k * pas for k in range(n)]
        return {"x": xs, **{nom: [round(mu(x), 4) for x in xs] for nom, mu in ensembles.items()}}

    return {
        "note": echantillon(ENSEMBLES_NOTE, 0, 20, 0.5),
        "interet": echantillon(ENSEMBLES_INTERET, 0, 1, 0.05),
        "sortie": echantillon(ENSEMBLES_SORTIE, 0, 100, 1),
    }


def definition_systeme() -> dict:
    """Description complete du systeme (variables, ensembles, regles) pour l'interface admin."""
    return {
        "variables": {
            "notes": {"variables": ["algo", "prog", "maths"], "univers": [0, 20], "ensembles": {k: list(v) for k, v in PARAMS_NOTE.items()}},
            "interet": {"univers": [0, 1], "ensembles": {k: list(v) for k, v in PARAMS_INTERET.items()}},
            "adequation": {"univers": [0, 100], "ensembles": {k: list(v) for k, v in PARAMS_SORTIE.items()}},
        },
        "noms_variables": NOMS_VARIABLES,
        "decision": {
            "seuil_note": SEUIL_NOTE,
            "regle_acces": "SI note1 est NON faible ET note2 est NON faible ALORS acces "
                           "(NON = 1 - mu, ET = min ; acces accorde si degre = 1)",
            "tolerance_ex_aequo": TOLERANCE_EX_AEQUO,
            "interet_choisi": INTERET_CHOISI,
            "interet_neutre": INTERET_NEUTRE,
        },
        "specialites": {
            code: {"label": sp["label"], "principale": sp["principale"], "secondaire": sp["secondaire"]}
            for code, sp in SPECIALITES.items()
        },
        "regles": {code: regles_pour(code) for code in SPECIALITES},
        "courbes": courbes_appartenance(),
    }


def expliquer(code: str, notes: dict, interet) -> str:
    """Calcul detaille, etape par etape, dans le style du TD4 (pour le rapport / la validation)."""
    ev = evaluer_specialite(code, notes, interet)
    lignes = [f"=== {code} - {ev['label']} ==="]
    if ev["statut"] != "ok":
        lignes.append("Données insuffisantes : " + ", ".join(ev["manquantes"]))
        return "\n".join(lignes)
    var_p, var_s = SPECIALITES[code]["principale"], SPECIALITES[code]["secondaire"]
    acces = degre_acces(code, notes)
    lignes.append("0) Regle d'acces : SI note1 est NON faible ET note2 est NON faible ALORS acces")
    for nom, v, mf, nf in zip(acces["requises"], acces["notes"], acces["mu_faible"], acces["mu_non_faible"]):
        lignes.append(f"   {nom} = {v:g} : mu_faible = {mf:g} -> NON faible = 1 - {mf:g} = {nf:g}")
    lignes.append(f"   degre d'acces = min({'; '.join(f'{x:g}' for x in acces['mu_non_faible'])}) = "
                  f"{acces['degre']:.4g} -> " + ("acces accorde" if acces["degre"] >= 1 else "acces refuse"))
    lignes.append("1) Fuzzification")
    for var in (var_p, var_s, "interet"):
        x = ev["entrees"][var]
        mus = ", ".join(f"mu_{n}({x:g}) = {m:g}" for n, m in ev["fuzzification"][var].items())
        lignes.append(f"   {NOMS_VARIABLES[var]} = {x:g} : {mus}")
    lignes.append("2) Regles activees (ET = min)")
    for r in ev["regles_activees"]:
        f = ev["fuzzification"]
        a, b, c = f[var_p][r["p"]], f[var_s][r["s"]], f["interet"][r["i"]]
        lignes.append(
            f"   {r['id']} : min({a:g}; {b:g}; {c:g}) = {r['force']:g}  ->  adéquation {r['sortie']}"
        )
    lignes.append("3) Agregation : max des sorties tronquees a la force de chaque regle")
    lignes.append("4) Defuzzification (centre de gravite) : "
                  f"adéquation = {ev['degre']:.2f} / 100  ->  {ev['interpretation']}")
    return "\n".join(lignes)
