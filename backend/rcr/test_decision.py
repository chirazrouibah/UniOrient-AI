"""
RCR - tests du module de decision partage (rcr/decision.py).

Execution (depuis le dossier backend) :
    python -m unittest rcr.test_decision -v

Les scenarios reprennent le tableau de la specification (moyennes IA, GL, CS).
Les notes sont choisies pour produire exactement ces moyennes de combinaison.
Le cas 4 (aucune specialite eligible) est couvert par Case2Tests (repli 2 : au moins une
moyenne >= 10) et Case3Tests (repli 3 : toutes les moyennes < 10).
"""
import unittest

from rcr.decision import (
    SPECIALITES,
    TYPE_CHOIX_REQUIS,
    TYPE_DONNEES_MANQUANTES,
    TYPE_ELIGIBLE,
    TYPE_RECOMMANDATION,
    decider,
    moyennes_combinaison,
)

TYPES_POSSIBLES = {TYPE_ELIGIBLE, TYPE_RECOMMANDATION, TYPE_CHOIX_REQUIS, TYPE_DONNEES_MANQUANTES}

# Exemple de l'etudiante : IA = 12.55, GL = 10.3, CS = 5.25
NOTES_CHIRAZ = {"algo": 17.6, "prog": 3, "maths": 7.5}


def notes_depuis_moyennes(ia, gl, cs):
    """Notes dont les moyennes de combinaison valent exactement (IA, GL, CS)."""
    return {
        "algo": ia + gl - cs,     # (maths + algo)/2 = IA, (algo + prog)/2 = GL
        "prog": gl + cs - ia,     # (algo + prog)/2 = GL, (maths + prog)/2 = CS
        "maths": ia + cs - gl,    # (maths + algo)/2 = IA, (maths + prog)/2 = CS
    }


def eligibles_par_seuil(ia, gl, cs):
    """Entree fournie par un moteur dans le scenario : specialites dont la moyenne vaut 10 ou plus."""
    return [code for code, m in (("IA", ia), ("GL", gl), ("CS", cs)) if m >= 10]


def lancer(ia, gl, cs, interets=None):
    return decider(eligibles_par_seuil(ia, gl, cs), notes_depuis_moyennes(ia, gl, cs), interets)


def repli(ia, gl, cs, interets=None):
    """Cas 4 : aucune specialite eligible fournie par le moteur, moyennes (IA, GL, CS) donnees."""
    return decider([], notes_depuis_moyennes(ia, gl, cs), interets)


def chiraz(interets=None):
    """Cas 4 avec les notes de l'exemple (IA 12.55, GL 10.3, CS 5.25), aucune eligible."""
    return decider([], dict(NOTES_CHIRAZ), interets)


def codes(r):
    return [x["code"] for x in r["recommandations"]]


class Scenario1Tests(unittest.TestCase):
    """Scenario 1 : 12 / 14 / 11, les trois eligibles -> selon l'interet."""

    def test_interet_gl_selectionne_gl(self):
        r = lancer(12, 14, 11, "GL")
        self.assertEqual(r["type"], TYPE_ELIGIBLE)
        self.assertEqual(r["cas"], 1)
        self.assertEqual(r["eligibles"], ["IA", "GL", "CS"])
        self.assertEqual(r["selection"], "GL")
        self.assertTrue(r["est_eligible"])
        self.assertEqual(r["recommandations"], [])

    def test_interet_ia_selectionne_ia(self):
        self.assertEqual(lancer(12, 14, 11, "IA")["selection"], "IA")

    def test_interet_cys_est_cs(self):
        self.assertEqual(lancer(12, 14, 11, "cys")["selection"], "CS")

    def test_sans_interet_choix_requis(self):
        r = lancer(12, 14, 11, None)
        self.assertEqual(r["type"], TYPE_CHOIX_REQUIS)
        self.assertIsNone(r["selection"])
        self.assertEqual(r["eligibles"], ["IA", "GL", "CS"])
        self.assertEqual(r["candidats"], ["IA", "GL", "CS"])
        self.assertFalse(r["est_eligible"])


class Scenario2Tests(unittest.TestCase):
    """Scenario 2 : 12 / 8 / 7, une seule eligible (IA) -> automatique."""

    def test_ia_automatique(self):
        r = lancer(12, 8, 7, None)
        self.assertEqual(r["type"], TYPE_ELIGIBLE)
        self.assertEqual(r["cas"], 2)
        self.assertEqual(r["selection"], "IA")
        self.assertEqual(r["eligibles"], ["IA"])

    def test_interet_ne_remplace_pas_eligibilite(self):
        self.assertEqual(lancer(12, 8, 7, "GL")["selection"], "IA")
        self.assertEqual(lancer(12, 8, 7, "CS")["selection"], "IA")


class Scenario3Tests(unittest.TestCase):
    """Scenario 3 : 12 / 13 / 8, deux eligibles (IA, GL) -> selon l'interet parmi les deux."""

    def test_interet_gl(self):
        r = lancer(12, 13, 8, "GL")
        self.assertEqual(r["type"], TYPE_ELIGIBLE)
        self.assertEqual(r["cas"], 3)
        self.assertEqual(r["eligibles"], ["IA", "GL"])
        self.assertEqual(r["selection"], "GL")

    def test_interet_ia(self):
        self.assertEqual(lancer(12, 13, 8, "IA")["selection"], "IA")

    def test_cs_jamais_attribuee(self):
        r = lancer(12, 13, 8, "CS")
        self.assertEqual(r["type"], TYPE_CHOIX_REQUIS)
        self.assertIsNone(r["selection"])
        self.assertNotIn("CS", r["eligibles"])

    def test_sans_interet_choix_requis(self):
        r = lancer(12, 13, 8, None)
        self.assertEqual(r["type"], TYPE_CHOIX_REQUIS)
        self.assertIsNone(r["selection"])
        self.assertEqual(r["candidats"], ["IA", "GL"])


class Scenario4Tests(unittest.TestCase):
    """Scenario 4 : 5 / 7 / 6, aucune eligible et toutes < 10 -> GL recommandee, interet ignore."""

    def test_recommande_gl_sans_interet(self):
        r = lancer(5, 7, 6, None)
        self.assertEqual(r["type"], TYPE_RECOMMANDATION)
        self.assertEqual(r["cas"], 4)
        self.assertEqual(codes(r), ["GL"])
        self.assertEqual(r["recommandations"][0]["moyenne"], 7)

    def test_interet_ignore(self):
        for interet in ("IA", "CS", "GL"):
            with self.subTest(interet=interet):
                self.assertEqual(codes(lancer(5, 7, 6, interet)), ["GL"])

    def test_recommandation_non_eligible(self):
        r = lancer(5, 7, 6, "GL")
        self.assertFalse(r["est_eligible"])
        self.assertIsNone(r["selection"])
        self.assertEqual(r["eligibles"], [])
        self.assertIn("non éligible", r["message"])

    def test_moyennes_affichees(self):
        r = lancer(5, 7, 6, None)
        self.assertEqual(r["moyennes"], {"IA": 5, "GL": 7, "CS": 6})


class Scenario5Tests(unittest.TestCase):
    """Scenario 5 : 8 / 8 / 8, aucune eligible, egalite totale -> toutes affichees."""

    def test_toutes_les_specialites_affichees(self):
        r = lancer(8, 8, 8, None)
        self.assertEqual(r["type"], TYPE_RECOMMANDATION)
        self.assertEqual(codes(r), ["IA", "GL", "CS"])
        self.assertIsNone(r["selection"])

    def test_egalite_totale_avec_interet_toujours_toutes(self):
        self.assertEqual(len(lancer(8, 8, 8, "IA")["recommandations"]), 3)


class TieTests(unittest.TestCase):
    """Egalites entre les moyennes les plus hautes (cas 4, repli 3)."""

    def test_deux_specialites_a_egalite(self):
        r = lancer(9, 9, 5, None)
        self.assertEqual(r["type"], TYPE_RECOMMANDATION)
        self.assertEqual(codes(r), ["IA", "GL"])
        self.assertNotIn("CS", codes(r))

    def test_egalite_ia_cs_par_notes(self):
        # IA = (maths + algo)/2 = 9, CS = (maths + prog)/2 = 9, GL = (algo + prog)/2 = 6
        r = decider([], {"algo": 6, "prog": 6, "maths": 12})
        self.assertEqual(codes(r), ["IA", "CS"])

    def test_pas_de_selection_en_egalite(self):
        r = lancer(9, 9, 5, "IA")
        self.assertIsNone(r["selection"])


class MissingDataTests(unittest.TestCase):
    """Notes absentes et preferences absentes."""

    def test_cas4_matiere_manquante_pas_de_recommandation(self):
        r = decider([], {"algo": None, "prog": 8, "maths": 9})
        self.assertEqual(r["type"], TYPE_DONNEES_MANQUANTES)
        self.assertEqual(r["manquantes"], ["Algorithmique"])
        self.assertEqual(r["recommandations"], [])
        self.assertIsNone(r["selection"])
        self.assertFalse(r["est_eligible"])

    def test_cas4_toutes_notes_manquantes(self):
        r = decider([], None)
        self.assertEqual(r["type"], TYPE_DONNEES_MANQUANTES)
        self.assertEqual(r["manquantes"], ["Algorithmique", "Programmation", "Mathématiques"])

    def test_cas1_selection_sans_notes(self):
        r = decider(["IA", "GL", "CS"], None, "GL")
        self.assertEqual(r["type"], TYPE_ELIGIBLE)
        self.assertEqual(r["selection"], "GL")

    def test_cas2_selection_avec_notes_partielles(self):
        r = decider(["IA"], {"algo": 12}, None)
        self.assertEqual(r["selection"], "IA")
        self.assertIsNone(r["moyennes"]["GL"])

    def test_cas4_sans_interet_fonctionne(self):
        # IA = (6 + 7)/2 = 6.5 ; GL = (7 + 7)/2 = 7 ; CS = (6 + 7)/2 = 6.5 -> GL la plus haute
        r = decider([], {"algo": 7, "prog": 7, "maths": 6}, None)
        self.assertEqual(codes(r), ["GL"])


class InvalidInputTests(unittest.TestCase):
    """Entrees invalides : ValueError."""

    def test_notes_invalides(self):
        for valeur in (21, -0.5, "12", True, float("nan"), float("inf"), [12]):
            with self.subTest(valeur=valeur):
                with self.assertRaises(ValueError):
                    decider([], {"algo": valeur, "prog": 10, "maths": 10})

    def test_note_invalide_refusee_meme_si_selection_possible(self):
        with self.assertRaises(ValueError):
            decider(["IA", "GL", "CS"], {"algo": 25}, "GL")

    def test_matiere_inconnue(self):
        with self.assertRaises(ValueError):
            decider([], {"francais": 12})

    def test_specialite_eligible_inconnue(self):
        with self.assertRaises(ValueError):
            decider(["XX"], None, None)

    def test_liste_eligible_absente_ou_chaine(self):
        with self.assertRaises(ValueError):
            decider(None, None, None)
        with self.assertRaises(ValueError):
            decider("IA", None, None)

    def test_interet_inconnu(self):
        with self.assertRaises(ValueError):
            lancer(12, 14, 11, "XX")

    def test_deux_interets_refuses(self):
        with self.assertRaises(ValueError):
            lancer(12, 14, 11, ["IA", "GL"])

    def test_interet_invalide_refuse_meme_en_cas4(self):
        with self.assertRaises(ValueError):
            lancer(5, 7, 6, "XX")


class DistinctionTests(unittest.TestCase):
    """Une specialite eligible ne doit jamais ressembler a une recommandation de repli."""

    def test_repli_jamais_selectionne(self):
        for ia, gl, cs in ((5, 7, 6), (8, 8, 8), (9, 9, 5)):
            with self.subTest(scenario=(ia, gl, cs)):
                r = lancer(ia, gl, cs, "GL")
                self.assertEqual(r["type"], TYPE_RECOMMANDATION)
                self.assertIsNone(r["selection"])
                self.assertEqual(r["eligibles"], [])
                self.assertFalse(r["est_eligible"])
                self.assertTrue(r["recommandations"])

    def test_eligible_sans_recommandation_de_repli(self):
        for ia, gl, cs, interet in ((12, 14, 11, "GL"), (12, 8, 7, None), (12, 13, 8, "IA")):
            with self.subTest(scenario=(ia, gl, cs)):
                r = lancer(ia, gl, cs, interet)
                self.assertEqual(r["type"], TYPE_ELIGIBLE)
                self.assertTrue(r["est_eligible"])
                self.assertEqual(r["recommandations"], [])

    def test_types_valides(self):
        for ia, gl, cs in ((12, 14, 11), (12, 8, 7), (12, 13, 8), (5, 7, 6), (8, 8, 8)):
            with self.subTest(scenario=(ia, gl, cs)):
                self.assertIn(lancer(ia, gl, cs, "GL")["type"], TYPES_POSSIBLES)


class Case2Tests(unittest.TestCase):
    """Repli 2 : aucune eligible, au moins une moyenne >= 10 (preference, plus haute, choix)."""

    def test_exemple_chiraz_interet_gl_recommande_gl(self):
        # Algo 17.6, Prog 3, Maths 7.5 : IA = 12.55, GL = 10.3 (>= 10), CS = 5.25
        r = chiraz("GL")
        self.assertEqual(r["type"], TYPE_RECOMMANDATION)
        self.assertEqual(codes(r), ["GL"])
        self.assertAlmostEqual(r["recommandations"][0]["moyenne"], 10.3)
        self.assertIsNone(r["selection"])
        self.assertFalse(r["est_eligible"])

    def test_exemple_chiraz_interet_ia_recommande_ia(self):
        r = chiraz("IA")
        self.assertEqual(codes(r), ["IA"])
        self.assertAlmostEqual(r["recommandations"][0]["moyenne"], 12.55)

    def test_exemple_chiraz_interet_cs_sous_10_recommande_alternative_la_plus_haute(self):
        # CS = 5.25 < 10 : pas recommandee ; IA (12.55) est la plus haute parmi celles >= 10
        r = chiraz("CS")
        self.assertEqual(codes(r), ["IA"])
        self.assertNotIn("CS", codes(r))

    def test_exemple_chiraz_sans_interet_choix_requis(self):
        r = chiraz(None)
        self.assertEqual(r["type"], TYPE_CHOIX_REQUIS)
        self.assertEqual(r["candidats"], ["IA", "GL"])
        self.assertIsNone(r["selection"])
        self.assertEqual(r["recommandations"], [])
        self.assertFalse(r["est_eligible"])

    def test_interet_au_seuil_prime_sur_une_moyenne_plus_haute(self):
        # (11, 12, 4) : IA = 11 (>= 10, interet), GL = 12 (plus haute) -> IA recommandee
        r = repli(11, 12, 4, "IA")
        self.assertEqual(codes(r), ["IA"])

    def test_une_seule_specialite_au_seuil_sans_interet(self):
        # (10, 5, 5) : seule IA atteint 10 -> recommandee automatiquement
        r = repli(10, 5, 5, None)
        self.assertEqual(r["type"], TYPE_RECOMMANDATION)
        self.assertEqual(codes(r), ["IA"])

    def test_une_seule_specialite_au_seuil_si_interet_sous_10(self):
        r = repli(10, 5, 5, "GL")
        self.assertEqual(codes(r), ["IA"])
        self.assertNotIn("toutes les moyennes", r["message"])

    def test_moyenne_exactement_10_atteint_le_seuil(self):
        r = repli(10, 5, 5, None)
        self.assertEqual(r["type"], TYPE_RECOMMANDATION)
        self.assertAlmostEqual(r["recommandations"][0]["moyenne"], 10)

    def test_interet_sous_10_egalite_entre_qualifiees_toutes_affichees(self):
        # (11, 11, 4) : IA = GL = 11, CS = 4 ; interet CS sous 10 -> IA et GL affichees
        r = repli(11, 11, 4, "CS")
        self.assertEqual(r["type"], TYPE_RECOMMANDATION)
        self.assertEqual(codes(r), ["IA", "GL"])
        self.assertIsNone(r["selection"])

    def test_interet_sous_10_deux_specialites_egales_au_sommet_toutes_affichees(self):
        # (8, 12, 12) : IA = 8 (interet, sous 10) ; GL = CS = 12 (egales au sommet) -> GL et CS,
        # aucune n'est choisie arbitrairement, et IA n'est pas recommandee
        r = repli(8, 12, 12, "IA")
        self.assertEqual(r["type"], TYPE_RECOMMANDATION)
        self.assertEqual(codes(r), ["GL", "CS"])
        self.assertNotIn("IA", codes(r))
        self.assertIsNone(r["selection"])
        self.assertIn("Génie Logiciel", r["message"])
        self.assertIn("Cybersécurité", r["message"])

    def test_sans_interet_deux_specialites_egales_choix_requis(self):
        r = repli(8, 12, 12, None)
        self.assertEqual(r["type"], TYPE_CHOIX_REQUIS)
        self.assertEqual(r["candidats"], ["GL", "CS"])
        self.assertEqual(r["recommandations"], [])

    def test_plusieurs_qualifiees_sans_interet_choix_requis(self):
        r = repli(11, 11, 4, None)
        self.assertEqual(r["type"], TYPE_CHOIX_REQUIS)
        self.assertEqual(r["candidats"], ["IA", "GL"])
        self.assertEqual(r["recommandations"], [])


class Case3Tests(unittest.TestCase):
    """Repli 3 : aucune eligible, toutes les moyennes < 10 : interet ignore, egalites toutes."""

    def test_exemple_2_recommande_ia_quel_que_soit_l_interet(self):
        # IA = 6, GL = 5.5, CS = 4.5
        for interet in ("IA", "GL", "CS", None):
            with self.subTest(interet=interet):
                r = repli(6, 5.5, 4.5, interet)
                self.assertEqual(r["type"], TYPE_RECOMMANDATION)
                self.assertEqual(codes(r), ["IA"])
                self.assertIsNone(r["selection"])
                self.assertEqual(r["candidats"], [])

    def test_plus_haute_recommandee_malgre_interet_different(self):
        # IA = 7, GL = 9, CS = 5 : interet IA ignore, GL (la plus haute) recommandee
        self.assertEqual(codes(repli(7, 9, 5, "IA")), ["GL"])

    def test_egalite_au_sommet_toutes_affichees(self):
        self.assertEqual(codes(repli(9, 9, 5, "CS")), ["IA", "GL"])

    def test_egalite_totale_toutes_affichees(self):
        self.assertEqual(codes(repli(8, 8, 8, "GL")), ["IA", "GL", "CS"])

    def test_proche_de_10_reste_repli_3(self):
        # IA = 9.99 : tout juste sous le seuil, donc repli 3 (interet ignore)
        r = repli(9.99, 5, 5, None)
        self.assertEqual(codes(r), ["IA"])
        self.assertIn("inférieures à 10", r["message"])

    def test_moyennes_9_5_9_9_9_recommande_cs(self):
        r = repli(9.5, 9, 9.9, None)
        self.assertEqual(r["type"], TYPE_RECOMMANDATION)
        self.assertEqual(codes(r), ["CS"])

    def test_jamais_ajourne_pour_des_notes_valides(self):
        r_cas = [
            repli(6, 5.5, 4.5, "IA"), repli(9, 9, 5, None), repli(8, 8, 8, "CS"),
            repli(11, 11, 4, "CS"), repli(10, 5, 5, None), chiraz("GL"), chiraz(None),
        ]
        for r in r_cas:
            with self.subTest(moyennes=r["moyennes"]):
                self.assertNotIn("Ajourn", r["message"])
                self.assertNotEqual(r["type"], TYPE_DONNEES_MANQUANTES)


class MappingTests(unittest.TestCase):
    """Moyennes de combinaison : IA = maths+algo, GL = algo+prog, CS = maths+prog."""

    def test_correspondance_des_matieres(self):
        m = moyennes_combinaison({"algo": 10, "prog": 4, "maths": 16})
        self.assertEqual(m, {"IA": 13, "GL": 7, "CS": 10})

    def test_ordre_canonique_des_eligibles(self):
        r = decider(["CS", "IA"], None, None)
        self.assertEqual(r["eligibles"], ["IA", "CS"])
        self.assertEqual(SPECIALITES, ("IA", "GL", "CS"))

    def test_deterministe(self):
        self.assertEqual(lancer(9, 9, 5, None), lancer(9, 9, 5, None))


if __name__ == "__main__":
    unittest.main()
