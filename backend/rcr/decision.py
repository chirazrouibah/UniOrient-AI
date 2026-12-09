"""
RCR - Etape 1 : module de decision partage (selection d'une specialite, cas 1 a 4).

Ce module ne decide PAS de l'eligibilite. Chaque moteur (classique, defaut, flou) garde ses
propres regles et transmet ici la liste des specialites qu'il considere eligibles.
Le module applique seulement le mecanisme de selection :

  Cas 1 : 3 specialites eligibles -> selection selon l'interet de l'etudiant.
  Cas 2 : 1 specialite eligible   -> selection automatique (l'interet ne la remplace pas).
  Cas 3 : 2 specialites eligibles -> selection selon l'interet, parmi les deux.
  Cas 4 : aucune eligible -> RECOMMANDATION NON ELIGIBLE, jamais une selection.
          Repli 2 (au moins une moyenne >= 10) : l'interet est retenu s'il atteint 10 ; sinon
          la plus haute moyenne parmi celles >= 10 (egalites toutes affichees) ; sans interet,
          plusieurs specialites >= 10 -> choix requis parmi elles.
          Repli 3 (toutes les moyennes < 10) : l'interet est ignore ; la plus haute moyenne
          est recommandee (egalites toutes affichees).
          Les numeros de repli 2 et 3 suivent la specification corrigee.

Moyennes de combinaison (chaque specialite = deux matieres) :
    IA : (Mathematiques + Algorithmique) / 2
    GL : (Algorithmique + Programmation) / 2
    CS : (Mathematiques + Programmation) / 2

Choix de conception (a valider avec l'enseignant) :
    - Cas 1 ou 3 sans interet utilisable (absent, ou hors des eligibles) : aucune selection,
      type "choix_requis" : l'etudiant doit choisir parmi les eligibles (candidats).
    - Cas 4 avec une matiere manquante : pas de recommandation, type "donnees_manquantes".
    - Cas 4, repli 2 : une moyenne egale a 10 atteint le seuil.
    - Cas 4, repli 2, sans interet et plusieurs specialites >= 10 : type "choix_requis",
      candidats = ces specialites (pas de recommandation automatique).
    - Cas 4, repli 2, interet < 10 et plusieurs specialites >= 10 : la plus haute moyenne est
      recommandee ; en cas d'egalite au sommet, toutes les egalites sont affichees.
    - Notes invalides (non numeriques, hors de 0 a 20) : ValueError.
"""
from __future__ import annotations

import math

SPECIALITES = ("IA", "GL", "CS")          # ordre canonique (utilise pour les egalites)
LIBELLES = {
    "IA": "Intelligence Artificielle",
    "GL": "Génie Logiciel",
    "CS": "Cybersécurité",
}
# Les deux matieres de chaque specialite (moyenne de combinaison)
MATIERES_SPEC = {
    "IA": ("maths", "algo"),
    "GL": ("algo", "prog"),
    "CS": ("maths", "prog"),
}
MATIERES = ("algo", "prog", "maths")
NOMS_MATIERES = {"algo": "Algorithmique", "prog": "Programmation", "maths": "Mathématiques"}
ALIAS = {"CYS": "CS"}                     # ancien code de la Cybersecurite
NOTE_MIN, NOTE_MAX = 0.0, 20.0
PRECISION = 6                             # comparaison des moyennes (evite les erreurs d'arrondi)

SEUIL_MOYENNE = 10.0                      # une moyenne >= 10 atteint le seuil (repli 2)

TYPE_ELIGIBLE = "eligible"
TYPE_RECOMMANDATION = "recommandation_non_eligible"
TYPE_CHOIX_REQUIS = "choix_requis"
TYPE_DONNEES_MANQUANTES = "donnees_manquantes"


# ---------------------------------------------------------------------------
# Validation des entrees
# ---------------------------------------------------------------------------

def _code(code):
    """Code de specialite normalise ('IA', 'GL' ou 'CS'). 'CYS' est accepte comme 'CS'."""
    if not isinstance(code, str):
        raise ValueError(f"Code de spécialité invalide : {code!r}")
    normalise = ALIAS.get(code.strip().upper(), code.strip().upper())
    if normalise not in SPECIALITES:
        raise ValueError(f"Spécialité inconnue : {code!r}")
    return normalise


def _note(matiere, valeur):
    """Note entre 0 et 20, ou None si absente. Leve ValueError si la valeur est invalide."""
    if valeur is None:
        return None
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise ValueError(f"Note invalide ({NOMS_MATIERES[matiere]}) : {valeur!r}")
    if math.isnan(valeur) or not NOTE_MIN <= valeur <= NOTE_MAX:
        raise ValueError(f"Note hors de 0 à 20 ({NOMS_MATIERES[matiere]}) : {valeur!r}")
    return float(valeur)


def _notes(notes):
    if notes is None:
        notes = {}
    inconnues = sorted(set(notes) - set(MATIERES))
    if inconnues:
        raise ValueError("Matière inconnue : " + ", ".join(str(x) for x in inconnues))
    return {m: _note(m, notes.get(m)) for m in MATIERES}


def _interet(interets):
    """Interet prioritaire (code) ou None. Plus d'un interet est refuse."""
    if interets is None:
        return None
    if isinstance(interets, str):
        interets = [interets]
    codes = {_code(c) for c in interets if c not in (None, "")}
    if len(codes) > 1:
        raise ValueError("Un seul intérêt prioritaire est attendu : " + ", ".join(sorted(codes)))
    return codes.pop() if codes else None


def _eligibles(eligibles):
    """Codes eligibles, dans l'ordre canonique IA, GL, CS."""
    if eligibles is None or isinstance(eligibles, str):
        raise ValueError("La liste des spécialités éligibles est attendue.")
    codes = {_code(c) for c in eligibles}
    return [c for c in SPECIALITES if c in codes]


# ---------------------------------------------------------------------------
# Moyennes de combinaison
# ---------------------------------------------------------------------------

def moyennes_combinaison(notes):
    """Moyenne de chaque specialite sur ses deux matieres, ou None si une matiere manque."""
    moyennes = {}
    for code in SPECIALITES:
        valeurs = [notes.get(m) for m in MATIERES_SPEC[code]]
        moyennes[code] = None if None in valeurs else round(sum(valeurs) / 2, PRECISION)
    return moyennes


def _cle(valeur):
    """Valeur de comparaison pour les egalites et le seuil."""
    return round(valeur, PRECISION)


def _fmt(valeur):
    return f"{valeur:g}"


def _libelles(codes):
    return ", ".join(LIBELLES[c] for c in codes)


# ---------------------------------------------------------------------------
# Resultat
# ---------------------------------------------------------------------------

def _resultat(type_, cas, eligibles, *, selection=None, recommandations=None, candidats=None,
              moyennes=None, manquantes=None, message=""):
    return {
        "type": type_,
        "cas": cas,
        "eligibles": list(eligibles),
        "est_eligible": type_ == TYPE_ELIGIBLE,
        "selection": selection,
        "recommandations": recommandations or [],
        "candidats": list(candidats or []),
        "moyennes": moyennes or {},
        "manquantes": manquantes or [],
        "message": message,
    }


# ---------------------------------------------------------------------------
# Cas 1, 2, 3 (eligibles) et cas 4 (repli)
# ---------------------------------------------------------------------------

def _cas_selection(cas, eligibles, interet, moyennes):
    """Cas 1 (3 eligibles) et cas 3 (2 eligibles) : selection selon l'interet."""
    if interet in eligibles:
        return _resultat(
            TYPE_ELIGIBLE, cas, eligibles, selection=interet, moyennes=moyennes,
            message=(f"Cas {cas} : {_libelles(eligibles)} sont éligibles. "
                     f"{LIBELLES[interet]} est retenue selon l'intérêt de l'étudiant."),
        )
    if interet is None:
        raison = "Aucun intérêt prioritaire n'est indiqué"
    else:
        raison = f"L'intérêt prioritaire ({LIBELLES[interet]}) n'est pas éligible"
    return _resultat(
        TYPE_CHOIX_REQUIS, cas, eligibles, candidats=eligibles, moyennes=moyennes,
        message=(f"Cas {cas} : {_libelles(eligibles)} sont éligibles. "
                 f"{raison} : l'étudiant doit choisir parmi elles."),
    )


def _cas_unique(eligibles, moyennes):
    """Cas 2 : une seule specialite eligible, attribuee automatiquement."""
    code = eligibles[0]
    return _resultat(
        TYPE_ELIGIBLE, 2, eligibles, selection=code, moyennes=moyennes,
        message=(f"Cas 2 : seule {LIBELLES[code]} est éligible. Elle est attribuée "
                 "automatiquement ; l'intérêt de l'étudiant ne la remplace pas."),
    )


def _recommandation_repli(codes, moyennes, message):
    """Recommandation non eligible pour une ou plusieurs specialites (egalites incluses)."""
    recommandations = [{"code": c, "label": LIBELLES[c], "moyenne": moyennes[c]} for c in codes]
    return _resultat(TYPE_RECOMMANDATION, 4, [], moyennes=moyennes,
                     recommandations=recommandations, message=message)


def _plus_hautes(codes, moyennes):
    """Specialites de codes ayant la moyenne la plus haute (egalites incluses), ordre canonique."""
    meilleure = max(_cle(moyennes[c]) for c in codes)
    return [c for c in codes if _cle(moyennes[c]) == meilleure]


def _repli_sous_seuil(moyennes):
    """Repli 3 : toutes les moyennes < 10. L'interet est ignore ; egalites toutes affichees."""
    recos = _plus_hautes(SPECIALITES, moyennes)
    valeur = _fmt(moyennes[recos[0]])
    debut = ("Aucune spécialité n'est éligible et toutes les moyennes de combinaison sont "
             "inférieures à 10. ")
    fin = " L'intérêt de l'étudiant n'est pas pris en compte."
    if len(recos) > 1:
        message = (debut + f"Plusieurs spécialités ont la même moyenne la plus haute ({valeur}) : "
                   f"{_libelles(recos)}. Ce sont des recommandations, non des spécialités "
                   "éligibles." + fin)
    else:
        message = (debut + f"Recommandation (non éligible) : {LIBELLES[recos[0]]}, "
                   f"moyenne la plus haute ({valeur})." + fin)
    return _recommandation_repli(recos, moyennes, message)


def _repli_au_seuil(seuil, moyennes, interet):
    """Repli 2 : au moins une moyenne >= 10. L'interet compte seulement s'il atteint 10."""
    debut = "Aucune spécialité n'est éligible. "
    if interet is not None and interet not in seuil:
        debut += (f"L'intérêt prioritaire ({LIBELLES[interet]}) a une moyenne inférieure à 10 "
                  f"({_fmt(moyennes[interet])}) : il n'est pas recommandé. ")

    if interet in seuil:
        message = (debut + f"Recommandation (non éligible) : {LIBELLES[interet]}, intérêt "
                   f"prioritaire de l'étudiant, moyenne de combinaison {_fmt(moyennes[interet])} "
                   "(au moins 10).")
        return _recommandation_repli([interet], moyennes, message)

    if interet is None and len(seuil) > 1:
        detail = ", ".join(f"{LIBELLES[c]} ({_fmt(moyennes[c])})" for c in seuil)
        return _resultat(
            TYPE_CHOIX_REQUIS, 4, [], candidats=seuil, moyennes=moyennes,
            message=(debut + f"Plusieurs spécialités ont une moyenne d'au moins 10 : {detail}. "
                     "Aucun intérêt prioritaire n'est indiqué : l'étudiant doit choisir parmi "
                     "elles. Ce ne sont pas des spécialités éligibles."),
        )

    recos = _plus_hautes(seuil, moyennes)
    valeur = _fmt(moyennes[recos[0]])
    if len(recos) > 1:
        message = (debut + f"Plusieurs spécialités ont la même moyenne la plus haute parmi celles "
                   f"qui atteignent 10 ({valeur}) : {_libelles(recos)}. Ce sont des "
                   "recommandations, non des spécialités éligibles.")
    else:
        message = (debut + f"Recommandation (non éligible) : {LIBELLES[recos[0]]}, la plus haute "
                   f"parmi celles qui atteignent 10 ({valeur}).")
    return _recommandation_repli(recos, moyennes, message)


def _cas_recommandation(notes, moyennes, interet):
    """Cas 4 : aucune specialite eligible. Repli sur les moyennes, jamais une selection."""
    manquantes = [NOMS_MATIERES[m] for m in MATIERES if notes[m] is None]
    if manquantes:
        return _resultat(
            TYPE_DONNEES_MANQUANTES, 4, [], moyennes=moyennes, manquantes=manquantes,
            message=("Cas 4 : aucune spécialité n'est éligible, et la recommandation exige "
                     "toutes les notes. Matière(s) manquante(s) : " + ", ".join(manquantes) + "."),
        )

    seuil = [c for c in SPECIALITES if _cle(moyennes[c]) >= SEUIL_MOYENNE]
    if not seuil:
        return _repli_sous_seuil(moyennes)
    return _repli_au_seuil(seuil, moyennes, interet)


# ---------------------------------------------------------------------------
# Point d'entree
# ---------------------------------------------------------------------------

def decider(eligibles, notes=None, interets=None):
    """
    Applique le mecanisme de selection aux specialites eligibles fournies par un moteur.

    eligibles : codes eligibles selon le moteur ("IA", "GL", "CS" ; "CYS" accepte)
    notes     : {"algo": float|None, "prog": float|None, "maths": float|None} (optionnel)
    interets  : code de l'interet prioritaire, liste d'un seul code, ou None (optionnel)

    Retourne un dict : type, cas, eligibles, est_eligible, selection, recommandations,
    candidats, moyennes, manquantes, message. Leve ValueError si une entree est invalide.
    """
    codes = _eligibles(eligibles)
    notes_valides = _notes(notes)
    interet = _interet(interets)
    moyennes = moyennes_combinaison(notes_valides)

    if len(codes) == 3:
        return _cas_selection(1, codes, interet, moyennes)
    if len(codes) == 2:
        return _cas_selection(3, codes, interet, moyennes)
    if len(codes) == 1:
        return _cas_unique(codes, moyennes)
    return _cas_recommandation(notes_valides, moyennes, interet)
