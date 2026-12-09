# UniOrient-AI: University Orientation Platform

UniOrient-AI is a web platform that helps a student choose one of three university specializations: Artificial Intelligence (IA), Software Engineering (GL), or Cybersecurity (CYS). It works from the student's grades in Algorithmics, Programming and Mathematics, together with the student's interest in each specialization.

The project was developed for the final RCR 2026 practical work (TP). It applies three reasoning methods to the same student profile, compares their results, and combines them into one final orientation. The output is an orientation recommendation, not an official university admission decision.

**Authors:** Amani Boukercha and Chiraz Rouibah

## Reasoning methods

### 1. Classical reasoning

A rule-based engine with 22 rules. It works with facts and rules, derives new facts by forward chaining, and checks conclusions by resolution. It first determines academic access to each specialization, then the recommendations.

### 2. Default reasoning

A non-monotonic engine. Default rules reach a provisional conclusion when their precondition holds, and an exception can retract that conclusion later (revision).

- Six default rules, RD1 to RD6, cover access (RD1 to RD3) and recommendation (RD4 to RD6) for each specialization.
- The engine still works when a grade is missing. A missing grade in an exception does not retract a conclusion; it is reported as "no evidence to the contrary".
- Three choice rules, RD7 to RD9, select one specialization. Recommendations come first, then accessible specializations. Ties are broken by the student's interest, then by score (the average of the known grades for the specialization), then by the order IA, GL, CS. A specialization removed by an exception is never chosen. If none remains, the result is "no choice".

### 3. Fuzzy logic

A Mamdani fuzzy inference system. For each specialization, three inputs are used: the main grade, the secondary grade and the interest in that specialization. Each input has three levels (low, medium, high). The 27 rules cover every combination of levels and give an output of *faible*, *moyenne*, *bonne* or *excellente*. The engine computes a defuzzified compatibility degree for each specialization, with a label and an explanation.

### 4. Final orientation rule

The orientation rule produces the final result shown to the student. A specialization is eligible when the average of its two subjects is strictly greater than 10:

- IA: Mathematics and Algorithmics
- GL: Programming and Algorithmics
- CYS: Algorithmics and Programming

If the student chose an eligible specialization, it is kept. Otherwise, the eligible specialization with the highest average is chosen. If no specialization is eligible, the result stays pending. Ties are resolved by the order IA, GL, CYS.

The reasoning tabs of the administrator interface show the result of each method on its own, so they can be compared.

## Features by role

### Student

- Signs up with a matricule, a password, a first name and a last name. The sign-up also needs the QR code from the student card and a photo of the card (JPG or PNG, 5 MB maximum). The matricule must match the QR code. An OCR check confirms that the card shows the computer science branch. The photo is read in memory and is never stored.
- Selects the specializations of interest.
- Views the grades entered by the professors.
- Views the fuzzy-logic result and the final orientation.

### Professor

- Each professor has a predefined account linked to one module: Algorithmics, Programming or Mathematics.
- Searches students by matricule, last name or first name.
- Enters or updates the grade for their own module. A professor cannot change grades for another module.

### Administrator

- Uses a predefined administrator account.
- Views statistics and the list of students.
- Views the fuzzy-logic results for all students, and can run the fuzzy simulator.
- Views the orientation results for all students.
- Compares the three reasoning methods and produces a printable report.

## Project structure

```
backend/
  app/        FastAPI application: routes, authentication, database models,
              card checks, and the classical (rcr.py) and default (defaut.py) engines
  rcr/        fuzzy engine (flou.py), final orientation rule (orientation.py), tests
  db/         SQL scripts (schema.sql and test data)
  resultats/  saved results
frontend/
  src/        React application: student, professor and administrator spaces,
              reasoning tabs, comparison and printable report
```

## Technologies

- **Backend:** Python, FastAPI, SQLAlchemy, MySQL (XAMPP), PyJWT for authentication, bcrypt for password hashing, pytesseract and Pillow for the card check.
- **Frontend:** React and Vite.
- **Database:** MySQL, with tables for users, interests, grades, and the saved fuzzy-logic and orientation results.

## Test accounts

| Role | Email |
|------|-------|
| Administrator | admin@uniorient.local |
| Professor (Algorithmics) | prof.algorithmique@uniorient.local |
| Professor (Programming) | prof.programmation@uniorient.local |
| Professor (Mathematics) | prof.mathematiques@uniorient.local |

The passwords are not stored in this repository. Ask the project authors for them, or create your own accounts with the commands in the Setup section.

## Setup

### 1. Database (MySQL via XAMPP)

1. Open XAMPP and start MySQL.
2. Create the `uniorient` database, or run `backend/db/schema.sql` in phpMyAdmin.
3. The tables are also created automatically the first time the backend starts. The `resultats_flou` table is among them.
4. Accounts, grades and choices are not included. Export the database from phpMyAdmin if you need them.

### 2. Backend

The card check needs Tesseract OCR. By default the code looks for `C:\Program Files\Tesseract-OCR\tesseract.exe`. Set the `TESSERACT_CMD` variable to use another path.

    cd backend
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload --port 8000

Create the administrator account and the professor accounts (run from the `backend` folder):

    python -m app.create_admin
    python -m app.create_profs

API documentation: http://127.0.0.1:8000/docs

Optional variables:
- `DATABASE_URL` (default: `mysql+pymysql://root:@127.0.0.1:3306/uniorient`)
- `UNIORIENT_SECRET` (secret key for authentication tokens; change it for any real use)
- `TESSERACT_CMD` (path to the Tesseract executable)

### 3. Frontend

    cd frontend
    npm install
    npm run dev

Interface: http://localhost:5173

### 4. Tests

    cd backend
    python -m rcr.test_flou
    python -m rcr.test_orientation

The results are saved in `backend/rcr/resultats/`.
