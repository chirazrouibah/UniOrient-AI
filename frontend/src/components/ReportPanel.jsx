import './ReportPanel.css'
import { AXES, APPROCHES } from './comparaisonData'

// Rapport imprimable du projet, dans l'ordre du TP (modélisation, classique, défaut, flou, comparaison,
// conclusion et tests). Texte rédigé d'après le code réel ; aucun résultat calculé ici.

export default function ReportPanel() {
  return (
    <div className="panel-body rapport-panel">
      <div className="rapport-actions">
        <button type="button" className="secondary-btn" onClick={() => window.print()}>
          Imprimer ou enregistrer en PDF
        </button>
        <p className="panel-hint">Seul le rapport est imprimé, sans le menu.</p>
      </div>

      <article className="rapport-document">
        <header className="rapport-titre">
          <h3>Système d’orientation universitaire : raisonnement classique, par défaut et logique floue</h3>
          <p>UniOrient-AI · 4e année Ingéniorat IA · Université 8 Mai 1945 Guelma · 2026/2027</p>
        </header>

        <section className="rapport-section">
          <h4>1. Modélisation</h4>
          <p>
            La plateforme oriente un étudiant vers l’une de trois spécialités : Intelligence Artificielle (IA),
            Génie Logiciel (GL) et Cybersécurité (CS, nommée CYS dans le moteur flou). Chaque moteur reçoit les
            mêmes données : les notes d’Algorithmique, de Programmation et de Mathématiques sur 20, et un centre
            d’intérêt, c’est-à-dire une spécialité choisie avec un niveau Faible, Moyen ou Élevé.
          </p>
          <p>
            Une note est Faible en dessous de 10, Moyenne de 10 à 14 et Élevée à partir de 14. Les moteurs
            classique et par défaut exigent en plus une moyenne des trois notes d’au moins 10 ; le moteur flou
            ne l’exige pas.
          </p>
          <p>
            Les connaissances sont représentées par des faits et des règles. Le moteur classique utilise 22 règles
            (16 d’accès et 6 de recommandation). Le moteur par défaut utilise six règles par défaut (RD1 à RD6),
            chacune avec ses exceptions, et trois règles de choix (RD7 à RD9). Le moteur flou utilise 27 règles
            floues par spécialité.
          </p>
          <p>
            Le projet comporte dix profils de test (Profil test 1 à 10) et huit profils supplémentaires (S1 à S8)
            pour les notes manquantes, les révisions liées aux exceptions, l’absence d’intérêt et le cas limite
            d’une note de 10.
          </p>
        </section>

        <section className="rapport-section">
          <h4>2. Logique classique</h4>
          <p>
            Le moteur classique représente les faits et les règles en logique propositionnelle et en logique des
            prédicats. La route /logique/formule expose ses outils : table de vérité, forme normale négative,
            formes normales conjonctive et disjonctive, tableau sémantique, réfutation par résolution, forme
            prénexe et skolémisation.
          </p>
          <p>
            Pour un étudiant, les notes sont transformées en faits : niveau de chaque matière, moyenne acquise,
            niveau d’intérêt. Un chaînage avant applique les règles jusqu’à ce qu’aucune nouvelle conclusion
            n’apparaisse. Les conclusions d’accès et de recommandation sont ensuite vérifiées par résolution. Les
            règles sont monotones : une conclusion obtenue n’est jamais retirée.
          </p>
          <p>
            Les conclusions d’accès et de recommandation restent celles du moteur. La spécialité finale affichée dans
            l’onglet classique suit la règle des moyennes de l’orientation : la moyenne des deux matières de chaque
            spécialité doit être strictement supérieure à 10 pour être éligible ; le choix est respecté s’il est
            éligible, sinon la meilleure moyenne est retenue ; à égalité, l’ordre est IA, puis GL, puis CYS.
          </p>
          <p>
            Si une note manque, aucun fait de moyenne n’est produit et aucune règle d’accès ne se déclenche ; la
            spécialité finale reste en attente.
          </p>
        </section>

        <section className="rapport-section">
          <h4>3. Raisonnement par défaut</h4>
          <p>
            Le raisonnement par défaut conclut à partir de règles par défaut : une précondition suffit à conclure
            provisoirement, sauf si une exception est vraie. Par exemple, RD1 conclut à l’accès en IA si
            l’Algorithmique est au moins 10, sauf si les Mathématiques ou la moyenne sont inférieures à 10.
          </p>
          <p>
            Le raisonnement se déroule en deux phases. Phase 1 : conclusions provisoires. Phase 2 : révision, c’est-à-dire
            retrait des conclusions dont une exception est vraie. Une exception dont la note est inconnue ne retire
            pas la conclusion : elle est signalée comme hypothèse « aucune preuve contraire ».
          </p>
          <p>
            Le moteur choisit une spécialité unique (RD7 à RD9), mais ce choix n’est pas affiché comme résultat final.
            Le résultat final suit la règle des moyennes, comme dans la logique classique : deux matières, moyenne
            strictement supérieure à 10, et ordre IA, GL, CYS en cas d’égalité. Il reste en attente si une note manque.
            Ce n’est pas une décision officielle d’admission.
          </p>
          <p>
            Les conditions d’accès et de recommandation ne sont pas identiques à celles du moteur classique. Les
            écarts sont décrits dans la section Comparaison et ne sont pas corrigés.
          </p>
        </section>

        <section className="rapport-section">
          <h4>4. Logique floue</h4>
          <p>
            Le moteur flou traite chaque spécialité avec trois entrées : ses deux matières requises et l’intérêt. Les
            matières requises sont Algorithmique et Mathématiques pour IA, Programmation et Algorithmique pour GL,
            Algorithmique et Programmation pour CS. L’intérêt vaut 1 pour la spécialité choisie et 0,5 pour les autres.
          </p>
          <p>
            Chaque note est fuzzifiée en trois ensembles, faible, moyen et élevé, à fonctions triangulaires. Vingt-sept
            règles floues par spécialité, de la forme SI … ET … ET … ALORS adéquation, sont évaluées avec ET = minimum.
            Les sorties sont agrégées par maximum et défuzzifiées par centre de gravité : le degré d’adéquation est un
            nombre de 0 à 100, traduit en phrase (très bonne, bonne, moyenne ou faible adéquation).
          </p>
          <p>
            La décision repose sur une règle d’accès floue. Le degré d’accès à la spécialité choisie vaut 1 quand ses
            deux matières requises sont au moins 10. En dessous, il baisse progressivement : une note de 9 donne 0,9,
            sans accorder l’accès.
          </p>
          <p>
            Trois statuts. « En attente » si une matière requise manque : aucun résultat n’est calculé. « Confirmé »
            si l’accès est total : la spécialité choisie est retenue, même si une autre a un meilleur score. « Orienté »
            sinon : la spécialité la plus adaptée d’après les notes est proposée. Les spécialités à égalité (écart de
            0,5 point au plus) sont toutes affichées si elles ne sont pas accessibles ; sinon la première de la liste
            est retenue.
          </p>
        </section>

        <section className="rapport-section">
          <h4>5. Comparaison</h4>
          <p>
            Le tableau compare les trois approches sur les quatre axes du TP, puis sur les conditions d’éligibilité,
            qui font apparaître les écarts entre moteurs. Ces écarts sont décrits tels quels : aucun moteur n’a été
            modifié pour les aligner.
          </p>
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Axe</th>
                  {APPROCHES.map((approche) => (
                    <th key={approche.id}>{approche.label}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {AXES.map((axe) => (
                  <tr key={axe.titre}>
                    <td>
                      <span className="stu-name">{axe.titre}</span>
                    </td>
                    {APPROCHES.map((approche) => (
                      <td key={approche.id}>
                        {axe.cellules[approche.id].map((texte) => (
                          <p key={texte} className="comparaison-texte">
                            {texte}
                          </p>
                        ))}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rapport-section">
          <h4>6. Conclusion et tests</h4>
          <p>
            Tests. Le fichier rcr/test_flou.py contient des vérifications automatiques du moteur flou : nombre de
            règles, croissance du degré avec la note, effet du choix, équivalence entre l’acceptation et la règle « les
            deux matières requises sont au moins 10 » sur une grille de demi-points, statuts « en attente » et « aucun
            choix », et valeurs de référence d’un exercice de cours. Il s’exécute avec python -m rcr.test_flou.
          </p>
          <p>
            Les moteurs classique et par défaut n’ont pas encore de fichier de tests automatisés. Le classique vérifie
            ses conclusions par résolution à chaque analyse ; le moteur par défaut s’exécute sur les profils de test avec
            python -m app.defaut, qui écrit son résultat dans resultats/defaut.json.
          </p>
          <p>
            Les trois approches traitent le même problème avec des hypothèses différentes. Le raisonnement classique
            est le plus explicable et vérifiable : chaque conclusion renvoie à sa règle, et une note manquante bloque
            l’accès. Le raisonnement par défaut conclut malgré des notes manquantes et révise ses conclusions quand une
            exception apparaît, au prix de règles plus ajustées à la main et d’écarts de conditions avec le classique.
            La logique floue donne un degré nuancé et évite les effets de seuil, au prix de règles écrites à la main et
            d’une décision en plusieurs statuts.
          </p>
          <p>
            Limites connues : dans la base, le niveau d’intérêt n’est pas encore enregistré, et les calculs qui partent
            de la base utilisent le niveau Élevé. Les conditions d’accès diffèrent entre les trois moteurs. Les résultats
            sont des recommandations produites par les règles et calculs du projet, pas des décisions officielles
            d’admission.
          </p>
        </section>
      </article>
    </div>
  )
}
