"""
Résultat final de la logique floue, partagé par l'espace étudiant et l'espace admin.

Les deux espaces passent par la même fonction de calcul (rcr.flou.evaluer_etudiant) :
le résultat est recalculé à partir des notes et du choix enregistrés en base, puis
enregistré dans la table resultats_flou et relu depuis cette table.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Interet, Note, ResultatFlou
from rcr.flou import SPECIALITES, evaluer_etudiant, notes_depuis_modules


def _label(code: str | None) -> str | None:
    return SPECIALITES[code]["label"] if code else None


def evaluer_pour_etudiant(db: Session, user_id: int) -> dict:
    """Calcul à partir des notes et du choix enregistrés en base."""
    rows = db.scalars(select(Note).where(Note.etudiant_id == user_id)).all()
    notes = notes_depuis_modules({n.module: n.valeur for n in rows})
    choisis = db.scalars(select(Interet.specialite).where(Interet.user_id == user_id)).all()
    return evaluer_etudiant(notes, choisis[0] if choisis else None)


def enregistrer_resultat(db: Session, user_id: int, res: dict) -> ResultatFlou:
    """Crée ou met à jour la ligne de résultat de l'étudiant, puis la relit depuis la base."""
    dec = res["decision"]
    ligne = db.scalar(select(ResultatFlou).where(ResultatFlou.user_id == user_id))
    if ligne is None:
        ligne = ResultatFlou(user_id=user_id)
        db.add(ligne)
    ligne.choix = dec["choix"]
    ligne.recommandee = dec["recommandee"]
    ligne.statut = dec["statut"]
    ligne.degre = dec["degre_recommandee"]
    ligne.niveau_suffisant = bool(dec["niveau_suffisant"])
    db.commit()
    db.refresh(ligne)
    return ligne


def message_etudiant(statut: str, recommandee: str | None, niveau_suffisant: bool) -> str:
    """Texte court pour l'étudiant : aucune règle ni aucun calcul n'est mentionné."""
    if statut == "aucun_choix":
        return "Choisis une spécialité dans l’onglet Centres d’intérêt pour obtenir ton résultat."
    if statut == "en_attente":
        return "Ton résultat s’affichera dès que toutes les notes nécessaires à ta spécialité seront saisies."
    if statut == "confirme":
        return "Ta spécialité choisie est confirmée avec tes notes actuelles."
    if recommandee is None:
        return "Tes notes actuelles ne permettent pas de départager les spécialités. Parle-en à ton enseignant."
    if niveau_suffisant:
        return f"Ta spécialité choisie ne correspond pas le mieux à tes notes. Nous te recommandons : {_label(recommandee)}."
    return (
        "Tes notes restent sous 10 dans les matières de ta spécialité choisie. "
        f"Nous te recommandons : {_label(recommandee)}, et une remise à niveau est conseillée."
    )


def resultat_vers_dict(ligne: ResultatFlou | None) -> dict:
    """Forme commune du résultat final, lue depuis la table resultats_flou."""
    if ligne is None:
        return {
            "choix": None,
            "label_choix": None,
            "statut": "aucun_choix",
            "recommandee": None,
            "label_recommandee": None,
            "degre": None,
            "niveau_suffisant": False,
            "message": message_etudiant("aucun_choix", None, False),
        }
    return {
        "choix": ligne.choix,
        "label_choix": _label(ligne.choix),
        "statut": ligne.statut,
        "recommandee": ligne.recommandee,
        "label_recommandee": _label(ligne.recommandee),
        "degre": ligne.degre,
        "niveau_suffisant": bool(ligne.niveau_suffisant),
        "message": message_etudiant(ligne.statut, ligne.recommandee, bool(ligne.niveau_suffisant)),
    }
