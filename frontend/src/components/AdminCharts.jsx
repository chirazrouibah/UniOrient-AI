import { Tilt } from './Motion'

// Graphiques de l'accueil admin, alimentés par GET /admin/statistiques.
// Les chiffres des spécialités viennent du moteur RCR (les mêmes résultats que ceux
// vus par les étudiants). Barres horizontales en CSS : une série par graphique,
// donc pas de légende (le titre dit ce qui est tracé).

const fmt = (n) => n.toLocaleString('fr-FR', { maximumFractionDigits: 2 })

function BarRow({ label, value, max, valueText, title, slot = 1 }) {
  const pct = value != null && max > 0 ? Math.min((value / max) * 100, 100) : 0
  return (
    <div className="chart-row" title={title}>
      <span className="chart-label">{label}</span>
      <div className="chart-track">
        {pct > 0 && <div className={`chart-bar slot-${slot}`} style={{ width: `${pct}%` }} />}
      </div>
      <span className="chart-value">{valueText}</span>
    </div>
  )
}

function ResultatsChart({ titre, note, specialites, champ, max }) {
  return (
    <Tilt>
    <figure className="chart-card">
      <h3>{titre}</h3>
      <p className="chart-note">{note}</p>
      {specialites.map((s, i) => (
        <BarRow
          key={s.code}
          slot={i + 1}
          label={s.label}
          value={s[champ]}
          max={max}
          valueText={s[champ]}
          title={`${s.label} : ${s[champ]} étudiant(s) sur ${max}`}
        />
      ))}
      <details className="chart-table">
        <summary>Voir le tableau</summary>
        <table>
          <thead>
            <tr>
              <th>Spécialité</th>
              <th>Étudiants</th>
            </tr>
          </thead>
          <tbody>
            {specialites.map((s) => (
              <tr key={s.code}>
                <td>{s.label}</td>
                <td>{s[champ]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
    </Tilt>
  )
}

function ModulesChart({ modules }) {
  const ticks = [0, 5, 10, 15, 20]
  return (
    <Tilt>
    <figure className="chart-card">
      <h3>Moyenne par module (sur 20)</h3>
      <p className="chart-note">Moyenne des notes saisies par les professeurs, avec le nombre de notes manquantes.</p>
      {modules.map((m, i) => (
        <div key={m.module} className="chart-module">
          <BarRow
            slot={i + 1}
            label={
              <>
                {m.module}
                <small className="chart-sub">
                  {m.saisies} saisie(s) · {m.manquantes} manquante(s)
                </small>
              </>
            }
            value={m.moyenne}
            max={20}
            valueText={m.moyenne == null ? 'Aucune note' : `${fmt(m.moyenne)} / 20`}
            title={
              m.moyenne == null
                ? `${m.module} : aucune note saisie`
                : `${m.module} : moyenne ${fmt(m.moyenne)} / 20`
            }
          />
        </div>
      ))}
      <div className="chart-axis" aria-hidden="true">
        <span />
        <div className="chart-ticks">
          {ticks.map((t) => (
            <span key={t} style={{ left: `${(t / 20) * 100}%` }}>
              {t}
            </span>
          ))}
        </div>
        <span />
      </div>
      <details className="chart-table">
        <summary>Voir le tableau</summary>
        <table>
          <thead>
            <tr>
              <th>Module</th>
              <th>Moyenne</th>
              <th>Saisies</th>
              <th>Manquantes</th>
            </tr>
          </thead>
          <tbody>
            {modules.map((m) => (
              <tr key={m.module}>
                <td>{m.module}</td>
                <td>{m.moyenne == null ? '—' : fmt(m.moyenne)}</td>
                <td>{m.saisies}</td>
                <td>{m.manquantes}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
    </Tilt>
  )
}

export default function AdminCharts({ data }) {
  const analyses = data.analyses ?? 0
  const sansDonnees = analyses === 0
  return (
    <div className="admin-charts">
      <ResultatsChart
        titre="Spécialités recommandées"
        note={
          sansDonnees
            ? 'Aucun étudiant n’a encore ses 3 notes : pas de résultat à afficher.'
            : `Étudiants pour qui le moteur RCR recommande la spécialité, sur ${analyses} étudiant(s) analysé(s).`
        }
        specialites={data.specialites}
        champ="recommandees"
        max={Math.max(analyses, 1)}
      />
      <ResultatsChart
        titre="Spécialités accessibles"
        note={
          sansDonnees
            ? 'Aucun étudiant n’a encore ses 3 notes : pas de résultat à afficher.'
            : `Étudiants pour qui la spécialité est accessible (moyenne et niveau suffisants), sur ${analyses} étudiant(s) analysé(s).`
        }
        specialites={data.specialites}
        champ="accessibles"
        max={Math.max(analyses, 1)}
      />
      <ModulesChart modules={data.modules} />
    </div>
  )
}
