from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import Interet, Note, Role, User
from app.resultats_flou import enregistrer_resultat, evaluer_pour_etudiant, resultat_vers_dict
from app.orientation import calculer_et_enregistrer

router = APIRouter(prefix="/etudiant", tags=["etudiant"])

# Codes des 3 spécialités de départ du projet
Specialite = Literal["IA", "GL", "CYS"]

# Modules notés (les notes sont saisies par les professeurs)
MODULES = ["Algorithmique", "Programmation", "Mathématiques"]


class InteretsIn(BaseModel):
    # Un seul choix : exactement 1 spécialité
    specialites: list[Specialite] = Field(min_length=1, max_length=1)


class InteretsOut(BaseModel):
    specialites: list[Specialite]


def _require_etudiant(user: User) -> None:
    if user.role != Role.ETUDIANT:
        raise HTTPException(status_code=403, detail="Réservé aux étudiants")


@router.get("/interets", response_model=InteretsOut)
def get_interets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_etudiant(user)
    rows = db.scalars(select(Interet.specialite).where(Interet.user_id == user.id)).all()
    return {"specialites": sorted(rows)}


@router.put("/interets", response_model=InteretsOut)
def save_interets(
    data: InteretsIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_etudiant(user)
    # Supprime les doublons en gardant l'ordre
    chosen = list(dict.fromkeys(data.specialites))
    db.execute(delete(Interet).where(Interet.user_id == user.id))
    for code in chosen:
        db.add(Interet(user_id=user.id, specialite=code))
    db.commit()
    return {"specialites": chosen}


class NoteItemOut(BaseModel):
    module: str
    valeur: float | None


@router.get("/notes", response_model=list[NoteItemOut])
def get_notes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_etudiant(user)
    rows = db.scalars(select(Note).where(Note.etudiant_id == user.id)).all()
    valeurs = {n.module: n.valeur for n in rows}
    # Un élément par module, même si la note n'est pas encore saisie
    return [NoteItemOut(module=m, valeur=valeurs.get(m)) for m in MODULES]


# ---------------------------------------------------------------------------
# RCR - Etape 4 : logique floue (résultat final, sans règles)
# ---------------------------------------------------------------------------
class ResultatFinalOut(BaseModel):
    choix: str | None
    label_choix: str | None
    statut: str  # aucun_choix | en_attente | confirme | oriente
    recommandee: str | None
    label_recommandee: str | None
    niveau_suffisant: bool
    message: str


@router.get("/resultats/flou", response_model=ResultatFinalOut)
def get_resultats_flou(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_etudiant(user)
    # Même calcul que l'admin, puis enregistrement en base et relecture de la ligne enregistrée
    ligne = enregistrer_resultat(db, user.id, evaluer_pour_etudiant(db, user.id))
    return resultat_vers_dict(ligne)


# ---------------------------------------------------------------------------
# Spécialité finale (règle des moyennes > 10) : résultat affiché dans « Mes résultats »
# ---------------------------------------------------------------------------
@router.get("/orientation")
def get_orientation(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_etudiant(user)
    return calculer_et_enregistrer(db, user.id)
