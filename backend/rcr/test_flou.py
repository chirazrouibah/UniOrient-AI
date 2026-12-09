"""
RCR - Etape 4 : tests de la logique floue (choix UNIQUE de specialite + decision).

Execution (depuis le dossier backend) :
    python -m rcr.test_flou

Produit dans rcr/resultats/ (tout est calcule par rcr/flou.py : rien n'est ecrit a la main) :
    flou_resultats.csv      tableau recapitulatif (notes, choix, 3 degres, decision)
    flou_resultats.json     details complets (fuzzification + regles activees + decision)
    flou_courbes.png        fonctions d'appartenance (entrees et sortie)
    flou_decision.png       degres d'adequation des profils (comparaison sur les notes)
    flou_exemple_<...>.png  fuzzification + forme agregee + centre de gravite d'un profil
"""
import csv
import json
import os

from rcr.flou import (
    BASE_REGLES,
    INTERET_CHOISI,
    INTERET_NEUTRE,
    NOMS_VARIABLES,
    PARAMS_INTERET,
    PARAMS_NOTE,
    PARAMS_SORTIE,
    SEUIL_NOTE,
    degre_acces,
    SPECIALITES,
    courbes_appartenance,
    evaluer_etudiant,
    evaluer_specialite,
    expliquer,
    regles_pour,
    triangle,
)

DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultats")

# 10 profils de test (memes notes que le raisonnement classique, pour l'etape 5)
# + 3 profils qui illustrent la redirection / l'absence de specialite
# (nom neutre, algo, prog, maths, specialite choisie)
PROFILS = [
    ("Profil test 1", 17, 12, 16, "IA"),
    ("Profil test 2", 15, 17, 11, "GL"),
    ("Profil test 3", 10, 15, 12, "CYS"),
    ("Profil test 4", 8, 9, 10, "CYS"),
    ("Profil test 5", 16, 16, 16, "IA"),
    ("Profil test 6", 18, 18, 18, "GL"),
    ("Profil test 7", 14, 8, 15, "IA"),
    ("Profil test 8", 9, 16, 15, "GL"),
    ("Profil test 9", 10, 10, 10, "IA"),
    ("Profil test 10", 14, 14, 14, "CYS"),
    ("Test Redirection 1", 14, 5, 18, "GL"),    # fort en algo/maths, choisit GL
    ("Test Redirection 2", 18, 6, 17, "CYS"),   # tres fort en algo/maths, choisit CYS
    ("Test Limite basse", 9, 9, 9, "CYS"),      # juste sous le seuil classique
]
# Profil incomplet : illustre la gestion des informations manquantes
PROFIL_INCOMPLET = ("Profil incomplet (algo absente)", None, 12, 14, "IA")


def afficher_systeme():
    print("=" * 78)
    print("SYSTEME FLOU - DEFINITION")
    print("=" * 78)
    print("Entrees : algo, prog, maths (0-20) et interet (0-1) ; sortie : adequation (0-100)")
    print("Fonctions d'appartenance TRIANGULAIRES [a b c] (comme le TD4)")
    print("Ensembles flous des notes   :", PARAMS_NOTE)
    print("Ensembles flous de l'interet:", PARAMS_INTERET)
    print("Ensembles flous de sortie   :", PARAMS_SORTIE)
    print(f"Preference : specialite choisie -> interet = {INTERET_CHOISI} ; "
          f"non choisie -> interet = {INTERET_NEUTRE} (neutre)")
    print(f"Regle de decision : les 2 matieres requises du choix >= {SEUIL_NOTE:g} -> accepte ; sinon refus et "
          "suggestion de la specialite la plus adaptee d'apres les notes ; note requise manquante -> aucun resultat")
    for code, spec in SPECIALITES.items():
        print(
            f"\n{code} ({spec['label']}) : principale = {NOMS_VARIABLES[spec['principale']]}, "
            f"secondaire = {NOMS_VARIABLES[spec['secondaire']]}"
        )
    print(f"\nBase de regles ({len(BASE_REGLES)} regles par specialite), exemple pour IA :")
    for r in regles_pour("IA"):
        print(f"  {r['id']:>3} : {r['texte']}")


def tester():
    lignes, details = [], []
    print("\n" + "=" * 78)
    print("RESULTATS (un seul choix par etudiant)")
    print("=" * 78)
    for nom, algo, prog, maths, choix in PROFILS + [PROFIL_INCOMPLET]:
        notes = {"algo": algo, "prog": prog, "maths": maths}
        res = evaluer_etudiant(notes, choix, avec_courbes=True)
        details.append({"nom": nom, **res})
        dec = res["decision"]
        print(f"\n{nom}  algo={algo} prog={prog} maths={maths}  choix={choix}")
        ligne = {"nom": nom, "algo": algo, "prog": prog, "maths": maths, "choix": choix}
        for e in res["evaluations"]:
            if e["statut"] == "ok":
                top = e["regles_activees"][0]
                marque = "  <- choix" if e["choisie"] else ""
                print(f"  {e['code']:<3} notes {e['aptitude']:6.2f} | avec preference {e['degre']:6.2f}  "
                      f"{e['interpretation']:<22} (regle dominante {top['id']}, force {top['force']}){marque}")
                ligne[e["code"]] = e["degre"]
            else:
                print(f"  {e['code']:<3}   --    Donnees insuffisantes")
                ligne[e["code"]] = ""
        ligne["decision"] = dec["statut"]
        ligne["recommandee"] = dec["recommandee"] or "-"
        lignes.append(ligne)
        print(f"  => decision : {dec['statut']} ; recommandee : {ligne['recommandee']}")
        print(f"     {dec['message']}")
    return lignes, details


def verifier():
    """Verifications automatiques (coherence du systeme)."""
    assert len(BASE_REGLES) == 27 and len(regles_pour("IA")) == 27
    # Monotonie : une meilleure note ne doit jamais baisser l'adequation
    for code in SPECIALITES:
        prec = -1
        for note in range(0, 21):
            d = evaluer_specialite(code, {"algo": note, "prog": note, "maths": note}, 1.0)["degre"]
            assert d >= prec - 1e-9, (code, note, d, prec)
            prec = d
    # Monotonie vis-a-vis de la preference : choisir une specialite ne baisse jamais son degre
    for code in SPECIALITES:
        sans = evaluer_specialite(code, {"algo": 12, "prog": 12, "maths": 12}, INTERET_NEUTRE)["degre"]
        avec = evaluer_specialite(code, {"algo": 12, "prog": 12, "maths": 12}, INTERET_CHOISI)["degre"]
        assert avec > sans
    # Donnees manquantes : aucune conclusion
    assert evaluer_specialite("IA", {"algo": None, "prog": 10, "maths": 10}, 1.0)["degre"] is None
    assert evaluer_etudiant({"algo": None, "prog": 10, "maths": 10}, "IA")["decision"]["statut"] == "en_attente"
    # Pas de choix -> pas de decision
    assert evaluer_etudiant({"algo": 10, "prog": 10, "maths": 10}, None)["decision"]["statut"] == "aucun_choix"
    # Un seul choix : plusieurs specialites sont refusees
    try:
        evaluer_etudiant({"algo": 10, "prog": 10, "maths": 10}, ["IA", "GL"])
        raise AssertionError("deux choix auraient du etre refuses")
    except ValueError:
        pass
    # Regle d'acces floue : NON faible ET NON faible (complement et min du cours)
    assert degre_acces("IA", {"algo": 10, "prog": 0, "maths": 10})["degre"] == 1.0
    assert abs(degre_acces("IA", {"algo": 9, "prog": 0, "maths": 15})["degre"] - 0.9) < 1e-9   # min(0,9 ; 1)
    assert abs(degre_acces("GL", {"algo": 5, "prog": 15, "maths": 0})["degre"] - 0.5) < 1e-9
    assert degre_acces("IA", {"algo": None, "prog": 0, "maths": 10}) is None
    # Equivalence avec la regle « les deux notes >= 10 » sur toute la grille des demi-points
    grille = [x / 2 for x in range(0, 41)]
    for a_ in grille:
        for m_ in grille:
            d = evaluer_etudiant({"algo": a_, "prog": 10, "maths": m_}, "IA")["decision"]["statut"]
            assert (d == "confirme") == (min(a_, m_) >= SEUIL_NOTE), (a_, m_, d)
    # Acceptation : les 2 matieres requises du choix >= 10 (10/10/10 passe)
    assert evaluer_etudiant({"algo": 10, "prog": 10, "maths": 10}, "IA")["decision"]["statut"] == "confirme"
    # Le choix est respecte meme si une autre specialite est meilleure (12/12/20 : IA bien meilleure)
    d = evaluer_etudiant({"algo": 12, "prog": 12, "maths": 20}, "CYS")["decision"]
    assert d["statut"] == "confirme" and d["recommandee"] == "CYS"
    # Les DEUX matieres requises doivent atteindre 10 (pas de compensation : 18 et 9,9 -> refuse)
    assert evaluer_etudiant({"algo": 18, "prog": 9.9, "maths": 10}, "GL")["decision"]["statut"] == "oriente"
    # Refus : suggestion d'apres les notes seules, en preferant les specialites dont les 2 matieres sont >= 10
    r1 = evaluer_etudiant({"algo": 14, "prog": 5, "maths": 18}, "GL")["decision"]
    assert r1["statut"] == "oriente" and r1["recommandee"] == "IA" and r1["niveau_suffisant"]
    r3 = evaluer_etudiant({"algo": 12, "prog": 16, "maths": 8}, "IA")["decision"]
    assert r3["statut"] == "oriente" and r3["recommandee"] in ("GL", "CYS") and r3["niveau_suffisant"]
    # Toutes les notes < 10 : refus, suggestion d'apres les notes, remise a niveau
    r2 = evaluer_etudiant({"algo": 9, "prog": 9, "maths": 9}, "CYS")["decision"]
    assert r2["statut"] == "oriente" and not r2["niveau_suffisant"]
    r4 = evaluer_etudiant({"algo": 8, "prog": 14, "maths": 6}, "IA")["decision"]
    assert r4["statut"] == "oriente" and r4["recommandee"] == "GL" and not r4["niveau_suffisant"]
    # La suggestion ne depend pas de la preference : meme notes, autre choix -> meme specialite
    notes = {"algo": 8, "prog": 14, "maths": 6}
    assert {evaluer_etudiant(notes, c)["decision"]["recommandee"] for c in ("IA", "CYS")} == {"GL"}
    # Note requise manquante -> AUCUN resultat ; note non requise manquante -> resultat possible
    assert evaluer_etudiant({"algo": 12, "prog": None, "maths": 15}, "GL")["decision"]["statut"] == "en_attente"
    d = evaluer_etudiant({"algo": 12, "prog": None, "maths": 15}, "IA")["decision"]
    assert d["statut"] == "confirme"      # IA n'a pas besoin de la programmation
    # Refus + comparaison impossible (une note necessaire aux autres specialites manque) -> aucun resultat
    d = evaluer_etudiant({"algo": 5, "prog": None, "maths": 15}, "IA")["decision"]
    assert d["statut"] == "en_attente" and d["manquantes"] == ["Programmation"]
    print("\nVerifications automatiques : OK (27 regles, monotonie, donnees manquantes, choix unique,"
          " acceptation >= 10, suggestion d'apres les notes)")


def verifier_td4():
    """Meme moteur de fonctions triangulaires que l'Exercice 4 du TD4 (ventilateur)."""
    moyenne = triangle(13, 17, 21)   # temperature Moyenne [13 17 21]
    elevee = triangle(18, 21, 24)    # temperature Elevee  [18 21 24]
    faible = triangle(10, 13, 16)    # temperature Faible  [10 13 16]
    assert abs(moyenne(14) - 0.25) < 1e-9          # mu_Moyenne(14) = 0.25 (valeur du TD)
    assert elevee(14) == 0.0                         # mu_Elevee(14) = 0
    assert abs(faible(14) - 2 / 3) < 1e-9            # (16-14)/3 = 0.667 (le TD arrondit a 0.65)
    print("Verification TD4 (fonctions triangulaires) : OK")


def exemple_detaille():
    """Calcul detaille d'un profil, dans le style du TD4 (pour le rapport)."""
    print("\n" + "=" * 78)
    print("EXEMPLE DETAILLE : Test Redirection 1 (algo = 14, prog = 5, maths = 18), choix = GL")
    print("=" * 78)
    notes = {"algo": 14, "prog": 5, "maths": 18}
    print("Comparaison equitable : les 3 specialites sont evaluees avec le MEME interet (1)")
    for code in SPECIALITES:
        print(expliquer(code, notes, INTERET_CHOISI))
        print()
    print(evaluer_etudiant(notes, "GL")["decision"]["message"])


def sauvegarder(lignes, details):
    os.makedirs(DOSSIER, exist_ok=True)
    with open(os.path.join(DOSSIER, "flou_resultats.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    with open(os.path.join(DOSSIER, "flou_resultats.json"), "w", encoding="utf-8") as f:
        json.dump(details, f, ensure_ascii=False, indent=2)
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("(matplotlib absent : pip install matplotlib pour tracer les graphiques)")
        print("Fichiers enregistres dans rcr/resultats/")
        return

    # 1) Fonctions d'appartenance (lues dans flou.py)
    c = courbes_appartenance()
    fig, axes = plt.subplots(1, 3, figsize=(15, 3.6))
    for ax, cle, titre in zip(
        axes, ("note", "interet", "sortie"),
        ("Notes (algo, prog, maths) /20", "Intérêt (0 = non choisie, 0.5 = neutre, 1 = choisie)",
         "Adéquation (0-100)"),
    ):
        for nom, ys in c[cle].items():
            if nom != "x":
                ax.plot(c[cle]["x"], ys, label=nom, linewidth=2)
        ax.set_title(titre, fontsize=10)
        ax.set_ylim(-0.02, 1.05)
        ax.set_ylabel("μ(x)")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(DOSSIER, "flou_courbes.png"), dpi=150)
    plt.close(fig)

    # 2) Degres d'adequation de tous les profils
    complets = [d for d in details if d["decision"]["statut"] != "en_attente"]
    noms = [d["nom"].replace("Test ", "T. ") + f"\n(choix {d['choix']})" for d in complets]
    fig, ax = plt.subplots(figsize=(15, 5))
    largeur = 0.27
    for k, code in enumerate(SPECIALITES):
        vals = [next(e["aptitude"] for e in d["evaluations"] if e["code"] == code) for d in complets]
        ax.bar([i + (k - 1) * largeur for i in range(len(complets))], vals, largeur, label=code)
    ax.set_xticks(range(len(complets)))
    ax.set_xticklabels(noms, fontsize=7, rotation=30, ha="right")
    ax.set_ylabel("Adéquation (0-100)")
    ax.set_ylim(0, 100)
    ax.set_title("Adéquation sur les notes par spécialité (même intérêt pour toutes : comparaison équitable)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(DOSSIER, "flou_decision.png"), dpi=150)
    plt.close(fig)

    # 3) Un profil en detail : fuzzification + forme agregee + centre de gravite
    d = next(x for x in details if x["nom"] == "Test Redirection 1")
    rec = d["decision"]["recommandee"]
    ev = next(e for e in d["evaluations"] if e["code"] == rec)
    fig, axes = plt.subplots(1, 3, figsize=(15, 3.8))
    for ax, cle, titre, marques in (
        (axes[0], "note", "Notes", [(ev["entrees"][v], v) for v in ev["variables_utilisees"][:2]]),
        (axes[1], "interet", "Intérêt", [(ev["entrees"]["interet"], "interet")]),
    ):
        for nom, ys in c[cle].items():
            if nom != "x":
                ax.plot(c[cle]["x"], ys, label=nom)
        for x, v in marques:
            ax.axvline(x, linestyle=":", color="k")
            ax.text(x, 1.02, f"{v}={x:g}", fontsize=8, ha="center")
        ax.set_title(titre); ax.legend(); ax.grid(alpha=0.3)
    for nom, ys in c["sortie"].items():
        if nom != "x":
            axes[2].plot(c["sortie"]["x"], ys, label=nom, alpha=0.5)
    xs = [p[0] for p in ev["agregation"]]
    axes[2].fill_between(xs, [p[1] for p in ev["agregation"]], alpha=0.4, color="tab:blue",
                         label="forme agrégée")
    axes[2].axvline(ev["centroide"], color="red", linestyle="--", label=f"centre de gravité = {ev['centroide']}")
    axes[2].set_title(f"Sortie — {rec} (profil « {d['nom']} »)"); axes[2].legend(fontsize=7)
    axes[2].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(DOSSIER, "flou_exemple_redirection.png"), dpi=150)
    plt.close(fig)
    print("Graphiques enregistres : flou_courbes.png, flou_decision.png, flou_exemple_redirection.png")
    print("Fichiers enregistres dans rcr/resultats/")


if __name__ == "__main__":
    afficher_systeme()
    lignes, details = tester()
    verifier()
    verifier_td4()
    exemple_detaille()
    sauvegarder(lignes, details)
