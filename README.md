# UniOrient-AI : plateforme d'orientation universitaire

UniOrient-AI est une plateforme web d'aide à l'orientation universitaire. À partir des notes et des intérêts de l'étudiant, elle recommande une spécialité (Intelligence Artificielle, Génie Logiciel ou Cybersécurité) avec trois méthodes de raisonnement : la logique classique, le raisonnement par défaut et la logique floue. Les résultats sont des recommandations d'orientation, et non des décisions officielles d'admission.

Projet de TP final RCR 2026, réalisé par **Amani Boukercha** et **Chiraz Rouibah**.

Ce dossier contient tout le projet :
- backend/ : API FastAPI (app/), moteur RCR (rcr/), scripts SQL (db/schema.sql et db/01_niveau_et_etudiants_test.sql)
- frontend/ : interface React + Vite (src/)

## 1. Base de données (MySQL via XAMPP)
1. Ouvrir XAMPP et démarrer MySQL.
2. Créer la base `uniorient` (ou exécuter backend/db/schema.sql dans phpMyAdmin).
3. Les tables sont aussi créées automatiquement au premier démarrage du backend.
4. Table `resultats_flou` : créée automatiquement (résultats finaux de la logique floue).
5. Les données (comptes, notes, choix) ne sont pas incluses : exporter la base depuis phpMyAdmin si nécessaire.

## 2. Backend
    cd backend
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload --port 8000

Documentation de l'API : http://127.0.0.1:8000/docs
Variables facultatives : DATABASE_URL (par défaut mysql+pymysql://root:@127.0.0.1:3306/uniorient), UNIORIENT_SECRET.

## 3. Frontend
    cd frontend
    npm install
    npm run dev

Interface : http://localhost:5173

## 4. Tests du moteur flou
    cd backend
    python -m rcr.test_flou

Les résultats sont enregistrés dans backend/rcr/resultats/.
