"""
Spécialité finale (règle des moyennes), partagée par l'espace étudiant et l'espace admin.

Source unique : rcr.orientation.decider. Chaque affichage passe par calculer_et_enregistrer, qui
recalcule à partir des notes et du choix enregistrés, puis écrit le résultat dans la table
resultats_orientation. Le statut académique n'est pas touché par ce module.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Interet, Note, ResultatOrientation
from rcr.flou import notes_depuis_modules
from rcr.orientation import decider


def evaluer_pour_etudiant(db: Session, user_id: int) -> dict:
    """Calcul à partir des notes et du choix enregistrés en base."""
    rows = db.scalars(select(Note).where(Note.etudiant_id == user_id)).all()
    notes = notes_depuis_modules({n.module: n.valeur for n in rows})
    choisis = db.scalars(select(Interet.specialite).where(Interet.user_id == user_id)).all()
    return decider(notes, choisis[0] if choisis else None)


def enregistrer_orientation(db: Session, user_id: int, res: dict) -> ResultatOrientation:
    """Crée ou met à jour la ligne de résultat de l'étudiant."""
    ligne = db.scalar(select(ResultatOrientation).where(ResultatOrientation.user_id == user_id))
    if ligne is None:
        ligne = ResultatOrientation(user_id=user_id)
        db.add(ligne)
    ligne.statut = res["statut"]
    ligne.choix = res["choix"]
    ligne.finale = res["finale"]
    ligne.raison = res["raison"]
    ligne.egalite = ",".join(res["egalite"]) or None
    ligne.moy_ia = res["moyennes"]["IA"]
    ligne.moy_gl = res["moyennes"]["GL"]
    ligne.moy_cys = res["moyennes"]["CYS"]
    db.commit()
    db.refresh(ligne)
    return ligne


def calculer_et_enregistrer(db: Session, user_id: int) -> dict:
    """Résultat complet de l'étudiant, enregistré en base (même calcul pour tous les espaces)."""
    res = evaluer_pour_etudiant(db, user_id)
    enregistrer_orientation(db, user_id, res)
    return res
