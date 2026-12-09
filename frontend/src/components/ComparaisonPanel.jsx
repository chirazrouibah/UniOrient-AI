import './ComparaisonPanel.css'
import { APPROCHES, AXES, NOTE_RESULTAT_CLASSIQUE } from './comparaisonData'

// Comparaison des trois approches du moteur RCR, rédigée d'après le code réel.
// Ce composant n'effectue aucun calcul et n'affiche aucun résultat simulé.

export default function ComparaisonPanel() {
  return (
    <div className="panel-body comparaison-panel">
      <h3>Comparaison des trois approches</h3>
      <p className="panel-hint">
        Résumé rédigé d’après le code. Les règles des moteurs ne sont pas modifiées pour les aligner.
      </p>

      <div className="admin-table-wrap">
        <table className="admin-table">
          <thead>
            <tr>
              <th className="cmp-th-critere">Critère</th>
              {APPROCHES.map((approche) => (
                <th key={approche.id} className={`cmp-th-${approche.id}`}>
                  {approche.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {AXES.map((axe) => (
              <tr key={axe.titre} className={axe.surligne ? 'cmp-ligne-accent' : undefined}>
                <td>
                  <span className="stu-name">{axe.titre}</span>
                </td>
                {APPROCHES.map((approche) => (
                  <td key={approche.id} className={`cmp-cell-${approche.id}`}>
                    <ul className="comparaison-liste">
                      {axe.cellules[approche.id].map((texte) => (
                        <li key={texte}>{texte}</li>
                      ))}
                    </ul>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="panel-note">{NOTE_RESULTAT_CLASSIQUE}</p>
    </div>
  )
}
