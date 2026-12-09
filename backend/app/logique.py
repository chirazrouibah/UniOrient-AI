"""
Routes /logique : exposent le moteur RCR (logique classique) a l'interface web.

Le moteur est le fichier rcr.py (copie de projet_etudiant_rcr_choix_unique.py)
place dans le dossier app/.
"""

import itertools
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import rcr
from app.db import get_db
from app.deps import get_current_user
from app.etudiant import MODULES
from app.models import Interet, Note, Role, User
from rcr.orientation import decider

router = APIRouter(prefix="/logique", tags=["logique"])

MAX_VARIABLES_TABLE = 8


# ------------------------------------------------------------
# Schemas
# ------------------------------------------------------------

class ProfilIn(BaseModel):
    # Une note absente est envoyee comme null
    algo: float | None = Field(default=None, ge=0, le=20)
    prog: float | None = Field(default=None, ge=0, le=20)
    maths: float | None = Field(default=None, ge=0, le=20)
    interets: list[Literal["IA", "GL", "CS", "CYS"]] = Field(default_factory=list, max_length=3)


class FormuleIn(BaseModel):
    mode: Literal["prop", "fol"]
    expression: str = Field(min_length=1, max_length=300)


# ------------------------------------------------------------
# Outils
# ------------------------------------------------------------

def _profil(algo, prog, maths, interets, nom=None, matricule=None) -> dict:
    notes = [None if x is None else float(x) for x in (algo, prog, maths)]
    moyenne = None if None in notes else sum(notes) / 3
    return {
        "nom": nom,
        "matricule": matricule,
        "algo": notes[0],
        "prog": notes[1],
        "maths": notes[2],
        "moyenne": moyenne,
        "interets": sorted({rcr.normaliser_interet(i) for i in interets}),
    }


def _orientation(profil: dict) -> dict:
    """Spécialité finale selon la règle des moyennes (même décision que l'orientation étudiante).

    Un seul choix est pris en compte : s'il y a plusieurs intérêts (ou aucun), la préférence est ignorée.
    """
    notes = {"algo": profil["algo"], "prog": profil["prog"], "maths": profil["maths"]}
    choix = [i for i in profil["interets"] if i]
    res = decider(notes, choix[0] if len(choix) == 1 else None)
    return {
        "statut": res["statut"],          # ok | en_attente
        "code": res["finale"],
        "specialite": res["label_finale"],
        "raison": res["raison"],
        "message": res["message"],
        "egalite": res["egalite"],
        "moyennes": res["moyennes"],
        "manquantes": res["manquantes"],
    }


def _analyser(profil: dict) -> dict:
    """Chainage avant + verification par resolution, en JSON."""
    resultat = rcr.analyse(profil)
    verification = rcr.verifier_par_resolution(profil, resultat)
    initiaux = set(resultat["faits_initiaux"])
    justification = resultat["justification"]

    def conclusion(code: str) -> dict:
        return {
            "code": code,
            "specialite": rcr.SPEC[code],
            "regle": justification.get(code),
        }

    return {
        "profil": {
            "nom": profil.get("nom"),
            "matricule": profil.get("matricule"),
            "algo": profil["algo"],
            "prog": profil["prog"],
            "maths": profil["maths"],
            "moyenne": None if profil["moyenne"] is None else round(profil["moyenne"], 2),
            "interets": profil["interets"],
        },
        "notes_manquantes": rcr.notes_manquantes(profil),
        "faits_initiaux": resultat["faits_initiaux"],
        "faits_deduits": [
            {"fait": f, "regle": justification[f]}
            for f in resultat["faits_deduits"]
            if f not in initiaux
        ],
        "accessibles": [conclusion(c) for c in resultat["accessibles"]],
        "recommandees": [conclusion(c) for c in resultat["recommandations"]],
        "resultat_final": _orientation(profil),
        "details_regles": resultat["details_regles"],
        "verification": [
            {"but": but, "demontre": bool(verification[but][0]), "coherent": bool(verification[but][1])}
            for but in rcr.ACCES + rcr.OBJECTIFS
        ],
    }


# ------------------------------------------------------------
# Routes
# ------------------------------------------------------------

@router.get("/regles")
def regles(user: User = Depends(get_current_user)):
    return {
        "seuils": {"moyenne": rcr.SEUIL_MOY, "acces": rcr.SEUIL_OK, "eleve": rcr.SEUIL_N},
        "regles": [
            {
                "numero": i,
                "texte": regle,
                "propositionnelle": rcr.show(rcr.parse(regle)),
                "premier_ordre": rcr.show_fol(rcr.parse_fol(rcr.regle_vers_fol(regle))),
            }
            for i, regle in enumerate(rcr.REGLES, 1)
        ],
    }


@router.post("/analyse")
def analyser(data: ProfilIn, user: User = Depends(get_current_user)):
    return _analyser(_profil(data.algo, data.prog, data.maths, data.interets))


@router.get("/mon-profil")
def mon_profil(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != Role.ETUDIANT:
        raise HTTPException(status_code=403, detail="Réservé aux étudiants")

    rows = db.scalars(select(Note).where(Note.etudiant_id == user.id)).all()
    valeurs = {n.module: n.valeur for n in rows}
    manquantes = [m for m in MODULES if m not in valeurs]
    if manquantes:
        raise HTTPException(
            status_code=409,
            detail="Notes manquantes : " + ", ".join(manquantes),
        )

    interets = db.scalars(select(Interet.specialite).where(Interet.user_id == user.id)).all()
    algo, prog, maths = (valeurs[m] for m in MODULES)
    nom = " ".join(x for x in (user.prenom, user.nom) if x) or None
    return _analyser(_profil(algo, prog, maths, interets, nom=nom, matricule=user.matricule))


@router.get("/profils-test")
def profils_test(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Analyse les etudiants inscrits (compte + 3 notes saisies). Reserve a l'admin."""
    if user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="Réservé à l'administrateur")

    resultats = []
    etudiants = db.scalars(select(User).where(User.role == Role.ETUDIANT).order_by(User.id)).all()
    for etu in etudiants:
        notes = {n.module: n.valeur for n in db.scalars(select(Note).where(Note.etudiant_id == etu.id)).all()}
        if any(notes.get(m) is None for m in MODULES):
            continue  # notes incompletes : on ne peut pas analyser ce profil
        interets = db.scalars(select(Interet.specialite).where(Interet.user_id == etu.id)).all()
        algo, prog, maths = (notes[m] for m in MODULES)
        nom = " ".join(x for x in (etu.prenom, etu.nom) if x) or None
        resultats.append(_analyser(_profil(algo, prog, maths, interets, nom=nom, matricule=etu.matricule)))
    return resultats


@router.post("/formule")
def formule(data: FormuleIn, user: User = Depends(get_current_user)):
    expression = data.expression.strip()
    try:
        if data.mode == "prop":
            return _formule_prop(expression)
        return _formule_fol(expression)
    except (ValueError, KeyError, IndexError) as erreur:
        raise HTTPException(status_code=400, detail="Formule invalide : " + str(erreur).replace("pres de None", "a la fin de la formule"))


def _formule_prop(expression: str) -> dict:
    f = rcr.parse(expression)
    noms = sorted(rcr.variables(f))
    if len(noms) > MAX_VARIABLES_TABLE:
        raise ValueError(f"Trop de variables ({len(noms)}). Maximum : {MAX_VARIABLES_TABLE}")

    lignes, resultats = [], []
    for valeurs in itertools.product([False, True], repeat=len(noms)):
        res = rcr.evaluate(f, dict(zip(noms, valeurs)))
        resultats.append(res)
        lignes.append({"valeurs": list(valeurs), "resultat": res})

    if all(resultats):
        nature = "tautologie"
    elif not any(resultats):
        nature = "contradiction"
    else:
        nature = "contingente"

    # Tableau semantique : branches de la NNF
    def developper(n):
        if rcr.is_literal(n):
            return [[n]]
        if n[0] == "or":
            return developper(n[1]) + developper(n[2])
        return [a + b for a in developper(n[1]) for b in developper(n[2])]

    branches = []
    for branche in developper(rcr.nnf(f)):
        positifs = {x[1] for x in branche if x[0] == "var"}
        negatifs = {x[1][1] for x in branche if x[0] == "not"}
        branches.append({
            "litteraux": [rcr.show(x) for x in branche],
            "fermee": bool(positifs & negatifs),
        })

    return {
        "mode": "prop",
        "initiale": rcr.show(f),
        "variables": noms,
        "nnf": rcr.show(rcr.nnf(f)),
        "fnc": rcr.format_cnf(rcr.cnf_clauses(f)),
        "fnd": rcr.format_dnf(rcr.dnf_terms(f)),
        "table": {"variables": noms, "lignes": lignes},
        "nature": nature,
        "satisfiable": any(resultats),
        "tableau": branches,
    }


def _formule_fol(expression: str) -> dict:
    f = rcr.parse_fol(expression)
    libres, liees = rcr.fol_variables(f)
    skolem = rcr.skolemize(f)
    return {
        "mode": "fol",
        "initiale": rcr.show_fol(f),
        "nnf": rcr.show_fol(rcr.fol_nnf(rcr.fol_eliminate_implications(f))),
        "prenexe": rcr.show_fol(rcr.prenex(f)),
        "skolem": rcr.show_fol(skolem),
        "sans_universels": rcr.show_fol(rcr.remove_universal_quantifiers(skolem)),
        "libres": sorted(libres),
        "liees": sorted(liees),
    }
