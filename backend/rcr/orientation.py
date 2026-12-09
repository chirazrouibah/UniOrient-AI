"""
Orientation finale de l'étudiant : règle des moyennes par spécialité.

Module indépendant des trois moteurs RCR (classique, défaut, flou) : il décide seulement la
spécialité finale à partir des notes et du choix enregistrés. Il ne modifie ni les règles ni les
résultats de ces moteurs et ne décide pas de l'admission académique.

Moyennes (deux matières par spécialité, moyenne simple), selon le mapping du moteur flou :
    IA  : (Mathématiques + Algorithmique) / 2
    GL  : (Programmation + Algorithmique) / 2
    CYS : (Algorithmique + Programmation) / 2     (GL et CYS ont donc la même moyenne)

Éligibilité : moyenne STRICTEMENT supérieure à 10 (une moyenne égale à 10 n'est pas éligible).

Décision, dans cet ordre :
    1. Une note manquante            -> en_attente : aucune spécialité attribuée, aucune moyenne inventée.
    2. Une seule spécialité éligible -> elle est attribuée, quel que soit le choix.
    3. Au moins deux éligibles       -> le choix est respecté s'il est éligible ; sinon la meilleure
                                        moyenne parmi les éligibles.
    4. Aucune éligible               -> le choix est ignoré ; la meilleure moyenne des trois est attribuée.
Égalité au sommet : départage par l'ordre fixe ORDRE ; toutes les spécialités à égalité sont signalées.
"""
from __future__ import annotations

ORDRE = ("IA", "GL", "CYS")  # ordre fixe : départage des égalités

MATIERES_SPEC = {
    "IA": ("maths", "algo"),
    "GL": ("prog", "algo"),
    "CYS": ("algo", "prog"),
}
NOMS_MATIERES = {"algo": "Algorithmique", "prog": "Programmation", "maths": "Mathématiques"}
NOMS_SPEC = {"IA": "Intelligence Artificielle", "GL": "Génie Logiciel", "CYS": "Cybersécurité"}

SEUIL = 10.0      # éligible si moyenne > SEUIL (strict)
DECIMALES = 6     # arrondi des moyennes : évite les erreurs de virgule flottante dans les égalités

RAISONS = ("choix_respecte", "unique_eligible", "meilleure_eligible", "aucune_eligible", "en_attente")


def _choix_normalise(choix):
    """None, 'IA', 'GL', 'CYS' ou 'CS' (alias de CYS). Toute autre valeur lève ValueError."""
    if choix is None or choix == "":
        return None
    code = str(choix).strip().upper()
    if code == "CS":
        code = "CYS"
    if code not in ORDRE:
        raise ValueError(f"Spécialité inconnue : {choix}")
    return code


def moyennes(notes: dict) -> dict:
    """Moyenne de chaque spécialité, ou None si l'une de ses deux matières manque."""
    resultat = {}
    for code in ORDRE:
        a, b = MATIERES_SPEC[code]
        va, vb = notes.get(a), notes.get(b)
        resultat[code] = None if va is None or vb is None else round((float(va) + float(vb)) / 2, DECIMALES)
    return resultat


def message_pour(raison: str, choix: str | None, finale: str | None, egalite: list) -> str:
    """Texte court destiné à l'étudiant (aucune règle ni calcul n'est mentionné)."""
    if raison == "en_attente":
        return "Ton résultat s’affichera dès que toutes les notes nécessaires seront saisies."
    if raison == "choix_respecte":
        texte = "Votre choix a été respecté car cette spécialité est éligible."
    elif raison == "unique_eligible":
        texte = "Une seule spécialité a une moyenne supérieure à 10 : elle vous a été attribuée."
    elif raison == "meilleure_eligible":
        if choix is None:
            texte = ("Aucun choix enregistré. La spécialité ayant la meilleure moyenne parmi les "
                     "spécialités éligibles vous a été attribuée.")
        else:
            texte = ("Votre choix n’étant pas éligible, la spécialité ayant la meilleure moyenne parmi "
                     "les spécialités éligibles vous a été attribuée.")
    else:  # aucune_eligible
        texte = ("Aucune spécialité n’a dépassé 10. La spécialité ayant la moyenne la plus élevée "
                 "vous a été attribuée.")
    if egalite:
        noms = ", ".join(NOMS_SPEC[c] for c in egalite)
        texte += f" Égalité de moyenne entre {noms} : {NOMS_SPEC[finale]} a été retenue selon l’ordre de départage."
    return texte


def decider_depuis_moyennes(moy: dict, choix=None, manquantes=None) -> dict:
    """Règle complète à partir des moyennes (IA, GL, CYS). Cœur de la décision, testable seul."""
    choix = _choix_normalise(choix)
    manquantes = list(manquantes or [])
    details = {}
    for code in ORDRE:
        a, b = MATIERES_SPEC[code]
        valeur = moy.get(code)
        details[code] = {
            "label": NOMS_SPEC[code],
            "matieres": [NOMS_MATIERES[a], NOMS_MATIERES[b]],
            "moyenne": valeur,
            "eligible": valeur is not None and valeur > SEUIL,
        }
    eligibles = [c for c in ORDRE if details[c]["eligible"]]
    base = {
        "choix": choix,
        "label_choix": NOMS_SPEC[choix] if choix else None,
        "moyennes": {c: moy.get(c) for c in ORDRE},
        "details": details,
        "eligibles": eligibles,
        "manquantes": manquantes,
    }

    if any(moy.get(c) is None for c in ORDRE):
        return _resultat(base, statut="en_attente", finale=None, raison="en_attente", egalite=[])

    if len(eligibles) == 1:
        finale = eligibles[0]
        raison = "choix_respecte" if choix == finale else "unique_eligible"
        egalite = []
    elif len(eligibles) >= 2 and choix in eligibles:
        finale = choix
        raison = "choix_respecte"
        egalite = []
    else:
        pool = eligibles if eligibles else list(ORDRE)
        top = max(moy[c] for c in pool)
        candidats = [c for c in ORDRE if c in pool and moy[c] == top]
        finale = candidats[0]
        egalite = candidats if len(candidats) > 1 else []
        raison = "meilleure_eligible" if eligibles else "aucune_eligible"

    return _resultat(base, statut="ok", finale=finale, raison=raison, egalite=egalite)


def _resultat(base: dict, *, statut, finale, raison, egalite) -> dict:
    return {
        **base,
        "statut": statut,
        "finale": finale,
        "label_finale": NOMS_SPEC[finale] if finale else None,
        "raison": raison,
        "egalite": egalite,
        "message": message_pour(raison, base["choix"], finale, egalite),
    }


def decider(notes: dict, choix=None) -> dict:
    """Règle complète à partir des notes {'algo', 'prog', 'maths'} (None si absente)."""
    moy = moyennes(notes)
    manquantes = [NOMS_MATIERES[m] for m in ("algo", "prog", "maths") if notes.get(m) is None]
    return decider_depuis_moyennes(moy, choix, manquantes)
