-- Schéma UniOrient-AI (MySQL), généré à partir de app/models.py
-- Le backend crée ces tables automatiquement au démarrage (init_db / create_all) ;
-- ce fichier sert seulement de référence ou à créer la base à la main.
CREATE DATABASE IF NOT EXISTS uniorient CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE uniorient;

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	matricule VARCHAR(50), 
	email VARCHAR(255), 
	nom VARCHAR(100), 
	prenom VARCHAR(100), 
	module VARCHAR(50), 
	password_hash VARCHAR(255) NOT NULL, 
	`role` VARCHAR(20) NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	PRIMARY KEY (id), 
	UNIQUE (matricule), 
	UNIQUE (email)
);

CREATE TABLE interets (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	specialite VARCHAR(10) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_interet_user_specialite UNIQUE (user_id, specialite), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE notes (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	etudiant_id INTEGER NOT NULL, 
	module VARCHAR(50) NOT NULL, 
	valeur FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_note_etudiant_module UNIQUE (etudiant_id, module), 
	FOREIGN KEY(etudiant_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE resultats_flou (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	choix VARCHAR(10), 
	recommandee VARCHAR(10), 
	statut VARCHAR(20) NOT NULL, 
	degre FLOAT, 
	niveau_suffisant BOOL NOT NULL, 
	calcule_le DATETIME NOT NULL DEFAULT (now()), 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
