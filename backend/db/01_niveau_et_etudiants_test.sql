-- Etape 1 : ajouter le niveau d'interet (sauvegarder la base avant)
ALTER TABLE interets ADD COLUMN niveau VARCHAR(10) NOT NULL DEFAULT 'Eleve';

-- Etape 2 : etudiants de test (noms fictifs, mot de passe inutilisable)
INSERT INTO users (matricule, email, nom, prenom, module, password_hash, role) VALUES
('TST001', NULL, 'Étudiant 01', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant'),
('TST002', NULL, 'Étudiant 02', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant'),
('TST003', NULL, 'Étudiant 03', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant'),
('TST004', NULL, 'Étudiant 04', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant'),
('TST005', NULL, 'Étudiant 05', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant'),
('TST006', NULL, 'Étudiant 06', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant'),
('TST007', NULL, 'Étudiant 07', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant'),
('TST008', NULL, 'Étudiant 08', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant'),
('TST009', NULL, 'Étudiant 09', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant'),
('TST010', NULL, 'Étudiant 10', 'Test', NULL, '$2b$12$VrmmmxHm/m0.wQVbE/tuheygDDSkicZKgm7e6pF2kFV5mCwmR7u3K', 'etudiant');

-- Etape 3 : notes
INSERT INTO notes (etudiant_id, module, valeur) VALUES
((SELECT id FROM users WHERE matricule = 'TST001'), 'Algorithmique', 14.6),
((SELECT id FROM users WHERE matricule = 'TST001'), 'Programmation', 16.5),
((SELECT id FROM users WHERE matricule = 'TST001'), 'Mathématiques', 16.6),
((SELECT id FROM users WHERE matricule = 'TST002'), 'Algorithmique', 13.0),
((SELECT id FROM users WHERE matricule = 'TST002'), 'Programmation', 10.4),
((SELECT id FROM users WHERE matricule = 'TST002'), 'Mathématiques', 10.8),
((SELECT id FROM users WHERE matricule = 'TST003'), 'Algorithmique', 12.1),
((SELECT id FROM users WHERE matricule = 'TST003'), 'Programmation', 16.8),
((SELECT id FROM users WHERE matricule = 'TST003'), 'Mathématiques', 17.9),
((SELECT id FROM users WHERE matricule = 'TST004'), 'Algorithmique', 16.7),
((SELECT id FROM users WHERE matricule = 'TST004'), 'Programmation', 12.6),
((SELECT id FROM users WHERE matricule = 'TST004'), 'Mathématiques', 12.7),
((SELECT id FROM users WHERE matricule = 'TST005'), 'Algorithmique', 17.8),
((SELECT id FROM users WHERE matricule = 'TST005'), 'Programmation', 12.1),
((SELECT id FROM users WHERE matricule = 'TST005'), 'Mathématiques', 15.2),
((SELECT id FROM users WHERE matricule = 'TST006'), 'Algorithmique', 12.1),
((SELECT id FROM users WHERE matricule = 'TST006'), 'Programmation', 14.6),
((SELECT id FROM users WHERE matricule = 'TST006'), 'Mathématiques', 12.9),
((SELECT id FROM users WHERE matricule = 'TST007'), 'Algorithmique', 16.2),
((SELECT id FROM users WHERE matricule = 'TST007'), 'Programmation', 18.1),
((SELECT id FROM users WHERE matricule = 'TST007'), 'Mathématiques', 12.4),
((SELECT id FROM users WHERE matricule = 'TST008'), 'Algorithmique', 12.4),
((SELECT id FROM users WHERE matricule = 'TST008'), 'Programmation', 10.7),
((SELECT id FROM users WHERE matricule = 'TST008'), 'Mathématiques', 15.3),
((SELECT id FROM users WHERE matricule = 'TST009'), 'Algorithmique', 9.3),
((SELECT id FROM users WHERE matricule = 'TST009'), 'Programmation', 13.3),
((SELECT id FROM users WHERE matricule = 'TST009'), 'Mathématiques', 8.0),
((SELECT id FROM users WHERE matricule = 'TST010'), 'Algorithmique', 9.5),
((SELECT id FROM users WHERE matricule = 'TST010'), 'Programmation', 5.9),
((SELECT id FROM users WHERE matricule = 'TST010'), 'Mathématiques', 14.4);

-- Etape 4 : interet (une seule specialite par etudiant de test)
INSERT INTO interets (user_id, specialite, niveau) VALUES
((SELECT id FROM users WHERE matricule = 'TST001'), 'IA', 'Eleve'),
((SELECT id FROM users WHERE matricule = 'TST002'), 'IA', 'Moyen'),
((SELECT id FROM users WHERE matricule = 'TST003'), 'GL', 'Eleve'),
((SELECT id FROM users WHERE matricule = 'TST004'), 'GL', 'Moyen'),
((SELECT id FROM users WHERE matricule = 'TST005'), 'CYS', 'Eleve'),
((SELECT id FROM users WHERE matricule = 'TST006'), 'CYS', 'Moyen'),
((SELECT id FROM users WHERE matricule = 'TST007'), 'IA', 'Faible'),
((SELECT id FROM users WHERE matricule = 'TST009'), 'CYS', 'Eleve');
