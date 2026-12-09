"""
Tests de la règle d'orientation finale (moyennes > 10, préférence, repli, égalités).

Lancer depuis le dossier backend :  python -m rcr.test_orientation
"""
from rcr.orientation import decider, decider_depuis_moyennes, moyennes

ECHECS = []
TOTAL = 0


def verifier(nom, condition, detail=""):
    global TOTAL
    TOTAL += 1
    if condition:
        print(f"OK    {nom}")
    else:
        ECHECS.append(nom)
        print(f"ECHEC {nom} {detail}")


def attendu(nom, res, finale, raison=None, egalite=None):
    verifier(f"{nom} : spécialité finale = {finale}", res["finale"] == finale, f"obtenu {res['finale']}")
    if raison is not None:
        verifier(f"{nom} : raison = {raison}", res["raison"] == raison, f"obtenu {res['raison']}")
    if egalite is not None:
        verifier(f"{nom} : égalité = {egalite}", res["egalite"] == egalite, f"obtenu {res['egalite']}")


# --- Les cinq exemples de la spécification (sur les moyennes) --------------------------------
attendu("Exemple 1 (préférence éligible)",
        decider_depuis_moyennes({"IA": 12, "GL": 15, "CYS": 8}, "IA"), "IA", "choix_respecte")
attendu("Exemple 2 (préférence non éligible)",
        decider_depuis_moyennes({"IA": 9, "GL": 14, "CYS": 12}, "IA"), "GL", "meilleure_eligible")
attendu("Exemple 3 (une seule éligible)",
        decider_depuis_moyennes({"IA": 13, "GL": 9, "CYS": 7}, "CYS"), "IA", "unique_eligible")
attendu("Exemple 4 (toutes <= 10, préférence ignorée)",
        decider_depuis_moyennes({"IA": 8, "GL": 9.5, "CYS": 7}, "IA"), "GL", "aucune_eligible")
r5 = decider_depuis_moyennes({"IA": 10, "GL": 10, "CYS": 10}, None)
attendu("Exemple 5 (toutes égales à 10)", r5, "IA", "aucune_eligible", ["IA", "GL", "CYS"])
verifier("Exemple 5 : aucune spécialité éligible", r5["eligibles"] == [])

# --- Seuil strict : 10 n'est pas éligible ---------------------------------------------------
r = decider_depuis_moyennes({"IA": 10, "GL": 10.5, "CYS": 9}, "IA")
verifier("10 exact non éligible, 10,5 éligible", r["eligibles"] == ["GL"], str(r["eligibles"]))
attendu("Seule la spécialité > 10 est attribuée", r, "GL", "unique_eligible")

# --- Nombre d'éligibles ---------------------------------------------------------------------
attendu("Deux éligibles, préférence éligible mais moins bonne",
        decider_depuis_moyennes({"IA": 11, "GL": 15, "CYS": 8}, "IA"), "IA", "choix_respecte")
attendu("Trois éligibles, préférence parmi eux (pas la meilleure)",
        decider_depuis_moyennes({"IA": 11, "GL": 12, "CYS": 13}, "GL"), "GL", "choix_respecte")
attendu("Trois éligibles, sans préférence : meilleure moyenne",
        decider_depuis_moyennes({"IA": 11, "GL": 12, "CYS": 13}, None), "CYS", "meilleure_eligible")
attendu("Deux éligibles, préférence non éligible : meilleure des deux",
        decider_depuis_moyennes({"IA": 9, "GL": 12, "CYS": 11}, "IA"), "GL", "meilleure_eligible")

# --- Égalités ---------------------------------------------------------------------------------
attendu("Égalité au sommet parmi les éligibles, préférence non éligible",
        decider_depuis_moyennes({"IA": 9, "GL": 12, "CYS": 12}, "IA"), "GL", "meilleure_eligible", ["GL", "CYS"])
attendu("Égalité au sommet, préférence éligible et tied",
        decider_depuis_moyennes({"IA": 12, "GL": 12, "CYS": 11}, "IA"), "IA", "choix_respecte")
verifier("Pas d'égalité quand un seul sommet",
         decider_depuis_moyennes({"IA": 8, "GL": 9.5, "CYS": 7}, None)["egalite"] == [])

# --- Notes brutes (chemin complet) ------------------------------------------------------------
notes_ok = {"algo": 12, "prog": 14, "maths": 14}   # IA 13, GL 13, CYS 13
r = decider(notes_ok, None)
verifier("Notes -> moyennes IA/GL/CYS", r["moyennes"] == {"IA": 13.0, "GL": 13.0, "CYS": 13.0}, str(r["moyennes"]))
attendu("Notes : trois éligibles égaux sans préférence", r, "IA", "meilleure_eligible", ["IA", "GL", "CYS"])

r = decider({"algo": 10, "prog": 10, "maths": 10}, "GL")
verifier("Notes à 10 partout : aucune éligible", r["eligibles"] == [] and r["raison"] == "aucune_eligible")

r = decider({"algo": 12, "prog": None, "maths": 14}, "IA")
verifier("Note manquante -> en_attente", r["statut"] == "en_attente" and r["finale"] is None, str(r["statut"]))
verifier("Note manquante : aucune moyenne inventée pour GL et CYS",
         r["moyennes"]["GL"] is None and r["moyennes"]["CYS"] is None)
verifier("Note manquante : matière signalée", r["manquantes"] == ["Programmation"], str(r["manquantes"]))

r = decider({"algo": None, "prog": None, "maths": None}, None)
verifier("Aucune note -> en_attente", r["statut"] == "en_attente")

# --- Choix ------------------------------------------------------------------------------------
verifier("Alias CS accepté pour Cybersécurité", decider(notes_ok, "CS")["choix"] == "CYS")
verifier("Choix absent accepté", decider(notes_ok, None)["choix"] is None)
try:
    decider(notes_ok, "XX")
    verifier("Code de spécialité inconnu refusé", False)
except ValueError:
    verifier("Code de spécialité inconnu refusé", True)

# --- Stabilité -------------------------------------------------------------------------------
verifier("Même entrée, même résultat", decider(notes_ok, "IA") == decider(notes_ok, "IA"))
verifier("moyennes() arrondit à 6 décimales", moyennes({"algo": 10.1, "prog": 10.2, "maths": 9})["IA"] == 9.55)

print()
print(f"{TOTAL - len(ECHECS)} / {TOTAL} vérifications réussies")
if ECHECS:
    raise SystemExit(f"Échecs : {len(ECHECS)}")
