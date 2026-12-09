from typing import get_args

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import rcr
from app.db import get_db
from app.deps import get_current_user
from app.etudiant import MODULES, Specialite
from app.logique import _profil
from app.resultats_flou import enregistrer_resultat, resultat_vers_dict
from app.orientation import calculer_et_enregistrer
from app.models import Interet, Note, Role, User
from rcr.flou import definition_systeme, evaluer_etudiant, notes_depuis_modules

router = APIRouter(prefix="/admin", tags=["admin"])


class StatsOut(BaseModel):
    etudiants: int
    professeurs: int


class NoteItemOut(BaseModel):
    module: str
    valeur: float | None


class EtudiantAdminOut(BaseModel):
    id: int
    matricule: str | None
    nom: str | None
    prenom: str | None
    specialites: list[str]
    notes: list[NoteItemOut]


def _require_admin(user: User) -> None:
    if user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="Réservé à l'administrateur")


@router.get("/stats", response_model=StatsOut)
def stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_admin(user)
    etudiants = db.scalar(
        select(func.count()).select_from(User).where(User.role == Role.ETUDIANT)
    )
    professeurs = db.scalar(
        select(func.count()).select_from(User).where(User.role == Role.PROFESSEUR)
    )
    return StatsOut(etudiants=etudiants or 0, professeurs=professeurs or 0)


@router.get("/etudiants", response_model=list[EtudiantAdminOut])
def list_etudiants(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_admin(user)
    students = db.scalars(
        select(User).where(User.role == Role.ETUDIANT).order_by(User.nom, User.prenom)
    ).all()
    interets = db.scalars(select(Interet)).all()
    notes = db.scalars(select(Note)).all()

    # On regroupe les lignes par étudiant (évite une requête par étudiant)
    specs_by_user: dict[int, list[str]] = {}
    for it in interets:
        specs_by_user.setdefault(it.user_id, []).append(it.specialite)
    notes_by_user: dict[int, dict[str, float]] = {}
    for n in notes:
        notes_by_user.setdefault(n.etudiant_id, {})[n.module] = n.valeur

    result = []
    for s in students:
        valeurs = notes_by_user.get(s.id, {})
        result.append(
            EtudiantAdminOut(
                id=s.id,
                matricule=s.matricule,
                nom=s.nom,
                prenom=s.prenom,
                specialites=sorted(specs_by_user.get(s.id, [])),
                notes=[NoteItemOut(module=m, valeur=valeurs.get(m)) for m in MODULES],
            )
        )
    return result


# Libellés des spécialités (les codes viennent de Specialite dans etudiant.py)
SPECIALITE_LABELS = {
    "IA": "Intelligence Artificielle",
    "GL": "Génie Logiciel",
    "CYS": "Cybersécurité",
}


# Codes du moteur RCR -> codes de la base (Cybersécurité : CS dans rcr.py, CYS en base)
RCR_VERS_SPEC = {"IA": "IA", "GL": "GL", "CS": "CYS"}


class SpecialiteStatOut(BaseModel):
    code: str
    label: str
    etudiants: int      # nombre d'étudiants qui ont choisi cette spécialité
    accessibles: int    # étudiants pour qui le moteur RCR rend la spécialité accessible
    recommandees: int   # étudiants pour qui le moteur RCR recommande la spécialité


class ModuleStatOut(BaseModel):
    module: str
    moyenne: float | None
    saisies: int
    manquantes: int


class StatistiquesOut(BaseModel):
    total_etudiants: int
    analyses: int       # étudiants ayant les 3 notes, donc analysés par le moteur RCR
    specialites: list[SpecialiteStatOut]
    modules: list[ModuleStatOut]


@router.get("/statistiques", response_model=StatistiquesOut)
def statistiques(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_admin(user)

    total = db.scalar(
        select(func.count()).select_from(User).where(User.role == Role.ETUDIANT)
    ) or 0

    # Nombre d'étudiants distincts ayant choisi chaque spécialité
    rows = db.execute(
        select(Interet.specialite, func.count(func.distinct(Interet.user_id)))
        .group_by(Interet.specialite)
    ).all()
    par_code = {code: count for code, count in rows}

    # Résultats du moteur RCR, calculés exactement comme pour les étudiants
    etudiant_ids = set(db.scalars(select(User.id).where(User.role == Role.ETUDIANT)).all())
    notes_par_etudiant = {}
    for etu_id, module, valeur in db.execute(select(Note.etudiant_id, Note.module, Note.valeur)).all():
        if etu_id in etudiant_ids:
            notes_par_etudiant.setdefault(etu_id, {})[module] = valeur
    interets_par_etudiant = {}
    for user_id, specialite in db.execute(select(Interet.user_id, Interet.specialite)).all():
        interets_par_etudiant.setdefault(user_id, []).append(specialite)

    accessibles = {code: 0 for code in get_args(Specialite)}
    recommandees = {code: 0 for code in get_args(Specialite)}
    analyses = 0
    for etu_id, notes in notes_par_etudiant.items():
        if any(notes.get(m) is None for m in MODULES):
            continue  # notes incomplètes : pas d'analyse pour cet étudiant
        algo, prog, maths = (notes[m] for m in MODULES)
        profil = _profil(algo, prog, maths, interets_par_etudiant.get(etu_id, []))
        resultat = rcr.analyse(profil)
        for code in resultat["accessibles"]:
            accessibles[RCR_VERS_SPEC[code.replace("Acces_", "")]] += 1
        for code in resultat["recommandations"]:
            recommandees[RCR_VERS_SPEC[code.replace("Reco_", "")]] += 1
        analyses += 1

    specialites = [
        SpecialiteStatOut(
            code=code,
            label=SPECIALITE_LABELS.get(code, code),
            etudiants=par_code.get(code, 0),
            accessibles=accessibles[code],
            recommandees=recommandees[code],
        )
        for code in get_args(Specialite)
    ]

    # Moyenne et nombre de notes saisies par module
    rows = db.execute(
        select(Note.module, func.avg(Note.valeur), func.count(Note.id))
        .group_by(Note.module)
    ).all()
    par_module = {module: (moy, nb) for module, moy, nb in rows}
    modules = []
    for module in MODULES:
        moy, nb = par_module.get(module, (None, 0))
        modules.append(
            ModuleStatOut(
                module=module,
                moyenne=round(float(moy), 2) if moy is not None else None,
                saisies=nb,
                manquantes=max(total - nb, 0),
            )
        )

    return StatistiquesOut(total_etudiants=total, analyses=analyses, specialites=specialites, modules=modules)


# ---------------------------------------------------------------------------
# RCR - Etape 4 : logique floue (onglet « Logique Floue » de l'admin)
# ---------------------------------------------------------------------------
class SimulationIn(BaseModel):
    algo: float | None = None
    prog: float | None = None
    maths: float | None = None
    choix: str | None = None  # une seule spécialité : IA, GL ou CYS (ou None)


def _resume_flou(res: dict) -> dict:
    """Garde l'essentiel de l'évaluation (les 5 règles les plus actives par spécialité)."""
    for e in res["evaluations"]:
        e["regles_activees"] = e["regles_activees"][:5]
    return res


def _choix_unique(interets: list[str]) -> str | None:
    """Un étudiant n'a qu'un choix : on garde le premier si d'anciennes données en contiennent plusieurs."""
    return interets[0] if interets else None


@router.get("/flou/systeme")
def flou_systeme(user: User = Depends(get_current_user)):
    _require_admin(user)
    return definition_systeme()


@router.get("/flou/etudiants")
def flou_etudiants(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Décision floue de chaque étudiant inscrit (notes et choix lus dans la base)."""
    _require_admin(user)
    students = db.scalars(
        select(User).where(User.role == Role.ETUDIANT).order_by(User.nom, User.prenom)
    ).all()
    notes_by_user: dict[int, dict[str, float]] = {}
    for n in db.scalars(select(Note)).all():
        notes_by_user.setdefault(n.etudiant_id, {})[n.module] = n.valeur
    interets_by_user: dict[int, list[str]] = {}
    for it in db.scalars(select(Interet)).all():
        interets_by_user.setdefault(it.user_id, []).append(it.specialite)

    result = []
    for s in students:
        notes = notes_depuis_modules(notes_by_user.get(s.id, {}))
        choix = _choix_unique(interets_by_user.get(s.id, []))
        res = evaluer_etudiant(notes, choix)
        # Résultat final enregistré en base (même calcul que l'espace étudiant)
        ligne = enregistrer_resultat(db, s.id, res)
        result.append(
            {
                "id": s.id,
                "matricule": s.matricule,
                "nom": s.nom,
                "prenom": s.prenom,
                **_resume_flou(res),
                "resultat_final": resultat_vers_dict(ligne),
            }
        )
    return result


@router.get("/flou/etudiant/{etudiant_id}")
def flou_etudiant(etudiant_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Détail complet (fuzzification, règles, courbes) pour un étudiant."""
    _require_admin(user)
    student = db.get(User, etudiant_id)
    if student is None or student.role != Role.ETUDIANT:
        raise HTTPException(status_code=404, detail="Étudiant introuvable")
    rows = db.scalars(select(Note).where(Note.etudiant_id == student.id)).all()
    notes = notes_depuis_modules({n.module: n.valeur for n in rows})
    interets = db.scalars(select(Interet.specialite).where(Interet.user_id == student.id)).all()
    res = evaluer_etudiant(notes, _choix_unique(list(interets)), avec_courbes=True)
    return {"id": student.id, "matricule": student.matricule, "nom": student.nom, "prenom": student.prenom, **res}


@router.post("/flou/simuler")
def flou_simuler(data: SimulationIn, user: User = Depends(get_current_user)):
    """Simulateur : évalue un profil saisi à la main (sans toucher à la base)."""
    _require_admin(user)
    for nom in ("algo", "prog", "maths"):
        v = getattr(data, nom)
        if v is not None and not 0 <= v <= 20:
            raise HTTPException(status_code=422, detail=f"{nom} doit être entre 0 et 20")
    notes = {"algo": data.algo, "prog": data.prog, "maths": data.maths}
    try:
        res = evaluer_etudiant(notes, data.choix, avec_courbes=True)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return _resume_flou(res)


# ---------------------------------------------------------------------------
# Spécialité finale par étudiant (même calcul que l'espace étudiant)
# ---------------------------------------------------------------------------
@router.get("/orientation/etudiants")
def orientation_etudiants(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_admin(user)
    students = db.scalars(
        select(User).where(User.role == Role.ETUDIANT).order_by(User.nom, User.prenom)
    ).all()
    result = []
    for s in students:
        res = calculer_et_enregistrer(db, s.id)
        result.append({"id": s.id, "matricule": s.matricule, "nom": s.nom, "prenom": s.prenom, **res})
    return result
