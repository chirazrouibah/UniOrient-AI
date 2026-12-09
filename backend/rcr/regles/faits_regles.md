# RCR - Faits et règles (logique classique)

Statut : VALIDÉ avec l'étudiante. Ce document est la référence de `app/rcr.py`.

## 1. Spécialités
- IA : Intelligence Artificielle
- GL : Génie Logiciel
- CYS : Cybersécurité (CS dans le code)

## 2. Faits de base (pour un étudiant e)
- note_algo(e) : note d'Algorithmique, entre 0 et 20 (peut être absente)
- note_prog(e) : note de Programmation, entre 0 et 20 (peut être absente)
- note_math(e) : note de Mathématiques, entre 0 et 20 (peut être absente)
- interet_IA(e), interet_GL(e), interet_CYS(e) : vrai si la spécialité est cochée

Règle générale : une règle ne s'applique que si toutes les notes qu'elle utilise sont connues. Sinon, rien n'est conclu.

## 3. Seuil et moyennes par spécialité
- Seuil d'accès S = 10/20.
- Moy_IA(e) = (note_algo + note_math) / 2
- Moy_GL(e) = note_prog
- Moy_CYS(e) = (note_algo + note_prog) / 2

## 4. Faits dérivés (dans le code)
- Moy_IA_OK si Moy_IA ≥ 10
- Moy_GL_OK si Moy_GL ≥ 10
- Moy_CS_OK si Moy_CYS ≥ 10

## 5. Règles de déduction
- R1 : Moy_IA_OK → Acces_IA
- R2 : Moy_GL_OK → Acces_GL
- R3 : Moy_CS_OK → Acces_CS
- R4 : Acces_IA ∧ Interet_IA → Reco_IA
- R5 : Acces_GL ∧ Interet_GL → Reco_GL
- R6 : Acces_CS ∧ Interet_CS → Reco_CS

## 6. Cas sans conclusion
Si une note nécessaire manque, le fait correspondant n'est pas établi. La spécialité n'est alors ni accessible ni recommandée, et le résultat affiche "données insuffisantes" (ce n'est pas un refus). Ce point servira à la comparaison avec le raisonnement par défaut.

## 7. Décisions validées
1. La moyenne d'une spécialité = moyenne des modules liés (IA : Algo + Maths, GL : Prog, CYS : Algo + Prog).
2. Recommandée = accessible ET intérêt coché. Pas de seuil de 14 pour la recommandation.
3. Les données sont lues depuis la base principale `uniorient`.
4. Les 10 profils de test sont dans `app/rcr.py` (DEF_PROFILS).
