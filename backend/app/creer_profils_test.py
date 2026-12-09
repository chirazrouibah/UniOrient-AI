import random
import secrets
import sys

from sqlalchemy import delete, select

from app.db import SessionLocal, init_db
from app.models import Interet, Note, Role, User
from app.security import hash_password

# Profils DE TEST uniquement (fictifs).
# Ils ont tous un matricule qui commence par TEST : on peut les supprimer seuls avec --supprimer.
PREFIXE = "TEST"
NOMBRE = 7
MODULES = ["Algorithmique", "Programmation", "Mathématiques"]
SPECIALITES = ["IA", "GL", "CYS"]


def creer_profils() -> None:
    init_db()
    db = SessionLocal()
    try:
        rng = random.Random()
        for i in range(1, NOMBRE + 1):
            matricule = f"{PREFIXE}{i:03d}"
            if db.scalar(select(User).where(User.matricule == matricule)) is not None:
                print(f"{matricule} existe déjà, ignoré.")
                continue

            # Mot de passe aléatoire : jamais affiché, jamais écrit. Il sert seulement à remplir la base.
            etudiant = User(
                matricule=matricule,
                nom="Test",
                prenom=f"Étudiant {i}",
                password_hash=hash_password(secrets.token_urlsafe(16)),
                role=Role.ETUDIANT,
            )
            db.add(etudiant)
            db.flush()  # donne un id à l'étudiant avant d'ajouter ses notes

            for module in MODULES:
                valeur = round(rng.uniform(4, 19), 1)
                db.add(Note(etudiant_id=etudiant.id, module=module, valeur=valeur))

            specialite = rng.choice(SPECIALITES)
            db.add(Interet(user_id=etudiant.id, specialite=specialite))

            db.commit()
            print(f"Profil créé : {matricule} | intérêt {specialite}")
    finally:
        db.close()


def supprimer_profils() -> None:
    db = SessionLocal()
    try:
        tests = db.scalars(
            select(User).where(User.matricule.like(f"{PREFIXE}%"), User.role == Role.ETUDIANT)
        ).all()
        if not tests:
            print("Aucun profil de test à supprimer.")
            return
        ids = [u.id for u in tests]
        for u in tests:
            print(f"Suppression : {u.matricule}")
        db.execute(delete(Note).where(Note.etudiant_id.in_(ids)))
        db.execute(delete(Interet).where(Interet.user_id.in_(ids)))
        db.execute(delete(User).where(User.id.in_(ids)))
        db.commit()
        print(f"{len(tests)} profil(s) de test supprimé(s). Les vrais étudiants n'ont pas été touchés.")
    finally:
        db.close()


if __name__ == "__main__":
    if "--supprimer" in sys.argv:
        supprimer_profils()
    else:
        creer_profils()
