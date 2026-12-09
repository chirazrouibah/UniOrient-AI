"""Routes /defaut : exposent le raisonnement par défaut à l'interface web.
Fichier indépendant de logique.py (logique classique)."""

from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import defaut, rcr
from app.db import get_db
from app.deps import get_current_user
from app.etudiant import MODULES
from app.models import Interet, Note, Role, User
from rcr.orientation import decider

router = APIRouter(prefix="/defaut", tags=["defaut"])


class ProfilDefautIn(BaseModel):
    # None = note absente (c'est tout l'intérêt du raisonnement par défaut)
    algo: Optional[float] = Field(default=None, ge=0, le=20)
    prog: Optional[float] = Field(default=None, ge=0, le=20)
    maths: Optional[float] = Field(default=None, ge=0, le=20)
    interets: list[Literal["IA", "GL", "CS", "CYS"]] = Field(default_factory=list, max_length=3)


def _profil(algo, prog, maths, interets, nom=None, matricule=None) -> dict:
    return {
        "nom": nom, "matricule": matricule,
        "algo": algo, "prog": prog, "maths": maths,
        "interets": sorted({rcr.normaliser_interet(i) for i in interets}),
    }


def _orientation(profil: dict) -> dict:
    """Spécialité finale selon la règle des moyennes (même décision que la logique classique).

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
    return {
        "profil": {k: profil.get(k) for k in ("nom", "matricule", "algo", "prog", "maths", "interets")},
        "defaut": defaut.raisonner(profil),
        "classique": defaut.classique(profil),  # None si une note manque
        "resultat_final": _orientation(profil),
    }


@router.get("/regles")
def regles(user: User = Depends(get_current_user)):
    return {
        "seuils": {"acces": defaut.SEUIL_OK, "eleve": defaut.SEUIL_N, "moyenne": defaut.SEUIL_MOY},
        "regles": [
            {
                "id": r["id"],
                "conclusion": r["conclusion"],
                "precondition": " et ".join(defaut._texte(c) for c in r["pre"]),
                "exceptions": [{"id": eid, "condition": defaut._texte(c)} for eid, c in r["exceptions"]],
            }
            for r in defaut.REGLES_DEFAUT
        ],
    }


@router.post("/analyse")
def analyser(data: ProfilDefautIn, user: User = Depends(get_current_user)):
    return _analyser(_profil(data.algo, data.prog, data.maths, data.interets))


@router.get("/mon-profil")
def mon_profil(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != Role.ETUDIANT:
        raise HTTPException(status_code=403, detail="Réservé aux étudiants")
    rows = db.scalars(select(Note).where(Note.etudiant_id == user.id)).all()
    valeurs = {n.module: n.valeur for n in rows}
    algo, prog, maths = (valeurs.get(m) for m in MODULES)  # absentes -> None
    interets = db.scalars(select(Interet.specialite).where(Interet.user_id == user.id)).all()
    nom = " ".join(x for x in (user.prenom, user.nom) if x) or None
    return _analyser(_profil(algo, prog, maths, interets, nom=nom, matricule=user.matricule))


# Etudiants affiches dans l'onglet (noms tels qu'ils sont dans la base)
ETUDIANTS_AFFICHES = ("Boukercha Amani", "Rouibah Chiraz", "Doua Kriba")
# Nombre de profils test affiches : les premiers de rcr.DEF_PROFILS
TESTS_AFFICHES = 7


def _cle(nom):
    return tuple(sorted(nom.lower().split()))


def _profil_base(u: User, db: Session) -> dict:
    rows = db.scalars(select(Note).where(Note.etudiant_id == u.id)).all()
    valeurs = {n.module: n.valeur for n in rows}
    algo, prog, maths = (valeurs.get(m) for m in MODULES)  # absentes -> None
    interets = db.scalars(select(Interet.specialite).where(Interet.user_id == u.id)).all()
    nom = " ".join(x for x in (u.prenom, u.nom) if x) or None
    return _profil(algo, prog, maths, interets, nom=nom, matricule=u.matricule)


@router.get("/profils-test")
def profils_test(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    par_nom = {}
    for u in db.scalars(select(User).where(User.role == Role.ETUDIANT)).all():
        par_nom[_cle(" ".join(x for x in (u.prenom, u.nom) if x))] = u
    profils = []
    for nom in ETUDIANTS_AFFICHES:
        u = par_nom.get(_cle(nom))
        if u is not None:
            profils.append(_profil_base(u, db))
    profils += rcr.DEF_PROFILS[:TESTS_AFFICHES]
    return [_analyser(p) for p in profils]


@router.get("/etudiants")
def etudiants(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="Réservé à l'administrateur")
    return [
        _analyser(_profil_base(u, db))
        for u in db.scalars(select(User).where(User.role == Role.ETUDIANT)).all()
    ]
