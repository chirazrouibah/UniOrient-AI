"""Raisonnement par défaut (logique non monotone) pour le système RCR.

Même seuils et mêmes profils que rcr.py (logique classique), pour une
comparaison équitable. Une note absente = None.

Le système retourne UNE SEULE spécialité (choix unique) :
  RD7 : parmi les recommandations finales ;
  RD8 : à défaut, parmi les spécialités accessibles.
Une spécialité retirée par une exception n'est jamais choisie.
"""
import json
import os

from app import rcr

SEUIL_OK = rcr.SEUIL_OK    # 10
SEUIL_N = rcr.SEUIL_N      # 14
SEUIL_MOY = rcr.SEUIL_MOY  # 10
CHAMPS = ("algo", "prog", "maths")

# Ordre de priorité en cas d'égalité totale (intérêt, puis score identiques)
SPECS = ("IA", "GL", "CS")

# Modules utilisés pour le score de chaque spécialité
MODULES_SPEC = {"IA": ("algo", "maths"), "GL": ("prog",), "CS": ("algo", "prog")}

# Condition note : ("note", champ, op, seuil) avec op dans {">=", "<"}
# Condition intérêt : ("interet", "IA"|"GL"|"CS")
REGLES_DEFAUT = [
    {"id": "RD1", "conclusion": "Acces_IA",
     "pre": [("note", "algo", ">=", SEUIL_OK)],
     "exceptions": [("E1a", ("note", "maths", "<", SEUIL_OK)),
                    ("E1b", ("note", "moyenne", "<", SEUIL_MOY))]},
    {"id": "RD2", "conclusion": "Acces_GL",
     "pre": [("note", "prog", ">=", SEUIL_OK)],
     "exceptions": [("E2a", ("note", "algo", "<", SEUIL_OK)),
                    ("E2b", ("note", "moyenne", "<", SEUIL_MOY))]},
    {"id": "RD3", "conclusion": "Acces_CS",
     "pre": [("note", "prog", ">=", SEUIL_OK)],
     "exceptions": [("E3", ("note", "moyenne", "<", SEUIL_MOY))]},
    {"id": "RD4", "conclusion": "Reco_IA",
     "pre": [("interet", "IA"), ("note", "algo", ">=", SEUIL_N)],
     "exceptions": [("E4a", ("note", "maths", "<", SEUIL_N)),
                    ("E4b", ("note", "moyenne", "<", SEUIL_MOY))]},
    {"id": "RD5", "conclusion": "Reco_GL",
     "pre": [("interet", "GL"), ("note", "prog", ">=", SEUIL_N)],
     "exceptions": [("E5a", ("note", "algo", "<", SEUIL_N)),
                    ("E5b", ("note", "moyenne", "<", SEUIL_MOY))]},
    {"id": "RD6", "conclusion": "Reco_CS",
     "pre": [("interet", "CS"), ("note", "prog", ">=", SEUIL_N)],
     "exceptions": [("E6", ("note", "moyenne", "<", SEUIL_MOY))]},
]

# Règles de choix unique (description, pour l'affichage et le rapport)
REGLES_CHOIX = [
    {"id": "RD7", "texte": "S'il existe des recommandations finales, choisir parmi elles "
                           "(priorité : intérêt coché, puis score le plus élevé, puis ordre IA > GL > CS)."},
    {"id": "RD8", "texte": "Sinon, choisir parmi les spécialités accessibles avec les mêmes priorités."},
    {"id": "RD9", "texte": "Une spécialité retirée par une exception n'est jamais choisie ; "
                           "si rien ne reste : aucun choix."},
]


# ---------- outils ----------

def _valeur(profil, champ):
    """Valeur numérique, ou None si inconnue (moyenne : 3 notes requises)."""
    if champ == "moyenne":
        vals = [_valeur(profil, c) for c in CHAMPS]
        return None if any(v is None for v in vals) else sum(vals) / 3
    v = profil.get(champ)
    return None if v is None else float(v)


def _compare(v, op, seuil):
    return v >= seuil if op == ">=" else v < seuil


def _texte(cond):
    if cond[0] == "interet":
        return "Interet_" + cond[1]
    return f"{cond[1]} {cond[2]} {cond[3]:g}"


def _interets(profil):
    """Spécialités dont l'intérêt est coché.

    Un intérêt de niveau Faible compte comme NON coché (cohérent avec le
    classique : la recommandation exige un intérêt Moyen ou Eleve).
    Si 'niveau_interet' est absent, on suppose Eleve.
    """
    if str(profil.get("niveau_interet", "Eleve")).strip().capitalize() == "Faible":
        return set()
    return {rcr.normaliser_interet(i) for i in profil.get("interets", [])}


def _precondition_ok(profil, cond):
    if cond[0] == "interet":
        return cond[1] in _interets(profil)
    v = _valeur(profil, cond[1])
    return v is not None and _compare(v, cond[2], cond[3])


# ---------- moteur ----------

def _justifier(d):
    if not d["provisoire"]:
        return f"{d['regle']} non applicable : {d['precondition']} non établi."
    if d["exceptions"]:
        exc = ", ".join(f"{e['id']} ({e['condition']}, valeur {e['valeur']})"
                        for e in d["exceptions"])
        return (f"{d['conclusion']} conclue provisoirement par {d['regle']}, "
                f"puis RETIRÉE (révision) : exception {exc}.")
    msg = f"{d['conclusion']} retenue par {d['regle']} ({d['precondition']})."
    if d["hypotheses"]:
        msg += " Hypothèses : " + " ; ".join(d["hypotheses"]) + "."
    return msg


def raisonner(profil):
    details = []
    for r in REGLES_DEFAUT:
        pre_ok = all(_precondition_ok(profil, c) for c in r["pre"])
        d = {"regle": r["id"], "conclusion": r["conclusion"],
             "precondition": " et ".join(_texte(c) for c in r["pre"]),
             "provisoire": pre_ok, "exceptions": [], "hypotheses": []}
        if pre_ok:
            for eid, cond in r["exceptions"]:
                v = _valeur(profil, cond[1])
                if v is None:
                    d["hypotheses"].append(
                        f"{cond[1]} inconnue ({eid}) : aucune preuve contraire")
                elif _compare(v, cond[2], cond[3]):
                    d["exceptions"].append(
                        {"id": eid, "condition": _texte(cond), "valeur": round(v, 2)})
        d["finale"] = pre_ok and not d["exceptions"]
        d["justification"] = _justifier(d)
        details.append(d)

    provisoire = [d["conclusion"] for d in details if d["provisoire"]]
    finale = [d["conclusion"] for d in details if d["finale"]]
    resultat = {
        "provisoire": provisoire,
        "finale": finale,
        "revisions": [c for c in provisoire if c not in finale],
        "accessibles": [c for c in finale if c.startswith("Acces_")],
        "recommandations": [c for c in finale if c.startswith("Reco_")],
        "details": details,
    }
    resultat["choix"] = choix_unique(profil, resultat)
    return resultat


def classique(profil):
    """Résultat de rcr.analyse, ou None si une note manque (il ne sait pas gérer)."""
    if any(_valeur(profil, c) is None for c in CHAMPS):
        return None
    p = {"algo": _valeur(profil, "algo"), "prog": _valeur(profil, "prog"),
         "maths": _valeur(profil, "maths"), "moyenne": _valeur(profil, "moyenne"),
         "interets": profil.get("interets", []),
         "niveau_interet": profil.get("niveau_interet", "Eleve")}
    res = rcr.analyse(p)
    return {"accessibles": res["accessibles"], "recommandations": res["recommandations"]}


# ---------- choix unique (RD7, RD8, RD9) ----------

def _code(conclusion):
    """'Reco_IA' -> 'IA'."""
    return conclusion.split("_", 1)[1]


def _score(profil, spec):
    """Moyenne de la spécialité sur les notes CONNUES.

    Retourne (score, partiel) : partiel=True si un module du score est inconnu.
    """
    modules = MODULES_SPEC[spec]
    connues = [v for v in (_valeur(profil, m) for m in modules) if v is not None]
    if not connues:
        return None, True
    return sum(connues) / len(connues), len(connues) < len(modules)


def _aucun_choix():
    return {"specialite": None, "regle": None, "score": None, "partiel": False,
            "candidats": [],
            "justification": ("Aucun choix : aucune spécialité accessible ou "
                              "recommandée ne subsiste après révision (RD9).")}


def _choisir(profil, recommandations, accessibles, retirees):
    """RD7 puis RD8. Une spécialité retirée par une exception n'est jamais choisie."""
    interdites = {_code(c) for c in retirees}
    interets = _interets(profil)

    for regle, source in (("RD7", recommandations), ("RD8", accessibles)):
        candidats = [_code(c) for c in source if _code(c) not in interdites]
        if not candidats:
            continue
        evalues = []
        for s in candidats:
            sc, partiel = _score(profil, s)
            evalues.append((s, sc, partiel))
        # Priorité : intérêt coché > score le plus élevé > ordre IA, GL, CS
        evalues.sort(key=lambda t: (t[0] in interets,
                                    -1 if t[1] is None else t[1],
                                    -SPECS.index(t[0])),
                     reverse=True)
        s, sc, partiel = evalues[0]
        origine = "recommandations" if regle == "RD7" else "spécialités accessibles"
        liste = ", ".join(f"{c}={'?' if v is None else round(v, 2)}" for c, v, _ in evalues)
        msg = (f"{s} choisie par {regle} parmi les {origine} ({liste}) ; "
               f"priorité : intérêt coché, puis score, puis ordre IA > GL > CS.")
        if partiel:
            msg += " Score partiel : une note du module est inconnue (hypothèse)."
        return {"specialite": s, "regle": regle,
                "score": None if sc is None else round(sc, 2),
                "partiel": partiel,
                "candidats": [c for c, _, _ in evalues],
                "justification": msg}
    return _aucun_choix()


def choix_unique(profil, res):
    """Choix unique du raisonnement par défaut (après révision)."""
    return _choisir(profil, res["recommandations"], res["accessibles"], res["revisions"])


def choix_classique(profil, cl):
    """Même règle de choix appliquée à la sortie du classique (comparaison équitable)."""
    if cl is None:
        return None
    return _choisir(profil, cl["recommandations"], cl["accessibles"], [])


# ---------- profils supplémentaires (notes absentes / exceptions) ----------

def _q(nom, algo, prog, maths, interets):
    return {"nom": nom, "matricule": "-", "algo": algo, "prog": prog,
            "maths": maths, "interets": interets}


PROFILS_SUPPL = [
    _q("S1 info manquante", 17, None, None, ["IA"]),
    _q("S2 revision maths", 17, None, 5, ["IA"]),
    _q("S3 revision algo", 6, 16, None, ["GL"]),
    _q("S4 aucune note", None, None, None, ["IA"]),
    _q("S5 revision complete", 2, 15, 3, ["CS"]),
    _q("S6 maths faible, CS", None, 16, 4, ["CS"]),
    _q("S7 sans interet", 12, 12, None, []),
    _q("S8 cas limite 10", 10, None, 10, ["IA"]),
]


# ---------- affichage et exécution ----------

def _fmt(codes):
    return ", ".join(c.split("_", 1)[1] + ("*" if c.startswith("Reco") else "")
                     for c in codes) or "-"


def _fmt_choix(ch):
    if ch is None:
        return "non applicable (notes manquantes)"
    return ch["specialite"] or "AUCUN"


def afficher(profil, res, cl):
    print("\n" + "=" * 78)
    print(f"{profil.get('nom')} | algo={profil['algo']} prog={profil['prog']} "
          f"maths={profil['maths']} | intérêts={profil.get('interets') or '-'} "
          f"(niveau {profil.get('niveau_interet', 'Eleve')})")
    print("Phase 1 (provisoire) :", ", ".join(res["provisoire"]) or "-")
    print("Phase 2 (finale)     :", ", ".join(res["finale"]) or "-")
    if res["revisions"]:
        print("RÉVISION effective   :", ", ".join(res["revisions"]))
    for d in res["details"]:
        if d["provisoire"]:
            print("  -", d["justification"])
    print("CHOIX UNIQUE (défaut):", _fmt_choix(res["choix"]))
    print("  ->", res["choix"]["justification"])
    if cl is None:
        print("Classique            : non applicable (notes manquantes)")
    else:
        print("Classique            : accès", _fmt(cl["accessibles"]),
              "| reco", _fmt(cl["recommandations"]))
        print("CHOIX UNIQUE (classique) :", _fmt_choix(choix_classique(profil, cl)))


def executer():
    profils = rcr.DEF_PROFILS + PROFILS_SUPPL
    sortie, complets, accords, accords_choix = [], 0, 0, 0
    avec_revision, sans_choix = 0, 0
    for p in profils:
        res, cl = raisonner(p), classique(p)
        cc = choix_classique(p, cl)
        afficher(p, res, cl)
        if res["revisions"]:
            avec_revision += 1
        if res["choix"]["specialite"] is None:
            sans_choix += 1
        if cl is not None:
            complets += 1
            if (cl["accessibles"] == res["accessibles"]
                    and cl["recommandations"] == res["recommandations"]):
                accords += 1
            if cc["specialite"] == res["choix"]["specialite"]:
                accords_choix += 1
        sortie.append({"profil": {k: p.get(k) for k in ("nom", "algo", "prog", "maths", "interets", "niveau_interet")},
                       "defaut": res, "classique": cl, "choix_classique": cc})

    print("\n" + "=" * 78)
    print(f"Profils analysés : {len(profils)}")
    print(f"Profils avec révision effective : {avec_revision}")
    print(f"Profils complets : {complets} | accord défaut/classique : {accords}/{complets}")
    print(f"Accord sur le CHOIX UNIQUE (profils complets) : {accords_choix}/{complets}")
    print(f"Profils où le classique est inapplicable : {len(profils) - complets}")
    print(f"Profils sans aucun choix (défaut) : {sans_choix}")

    dossier = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resultats")
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.normpath(os.path.join(dossier, "defaut.json"))
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, indent=2)
    print("Résultats enregistrés :", chemin)


if __name__ == "__main__":
    executer()
