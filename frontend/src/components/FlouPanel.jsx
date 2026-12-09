import { Fragment, useEffect, useState } from 'react'
import './FlouPanel.css'
import './LogiqueClassique.css'

const SPEC_ORDER = ['IA', 'GL', 'CYS']
const COULEURS = ['var(--accent-1)', 'var(--accent-2)', 'var(--accent-3)', '#f59e0b']
const VUES = [
  { id: 'systeme', label: 'Système' },
  { id: 'etudiants', label: 'Étudiants' },
  { id: 'simulateur', label: 'Simulateur' },
]
const LIBELLES_NOTES = { algo: 'Algorithmique', prog: 'Programmation', maths: 'Mathématiques' }

function toNum(valeur) {
  if (valeur === '' || valeur == null) return null
  const n = Number(valeur)
  return Number.isNaN(n) ? null : n
}

function valeur(v) {
  return v == null ? '—' : v
}

function Courbe({ titre, data, xLabel }) {
  const W = 320
  const H = 200
  const P = 36
  const xs = data.x
  const series = Object.keys(data).filter((k) => k !== 'x')
  const xMin = xs[0]
  const xMax = xs[xs.length - 1]
  const sx = (x) => P + ((x - xMin) / (xMax - xMin)) * (W - 2 * P)
  const sy = (y) => H - P - y * (H - 2 * P)

  return (
    <figure className="flou-chart">
      <figcaption>{titre}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={titre}>
        <line x1={P} y1={H - P} x2={W - P} y2={H - P} className="flou-axis" />
        <line x1={P} y1={P} x2={P} y2={H - P} className="flou-axis" />
        {[0, 0.5, 1].map((v) => (
          <text key={v} x={P - 6} y={sy(v) + 4} textAnchor="end" className="flou-tick">
            {v}
          </text>
        ))}
        <text x={P} y={H - P + 16} textAnchor="start" className="flou-tick">{xMin}</text>
        <text x={W - P} y={H - P + 16} textAnchor="end" className="flou-tick">{xMax}</text>
        <text x={W / 2} y={H - 4} textAnchor="middle" className="flou-tick">{xLabel}</text>
        {series.map((nom, i) => (
          <polyline
            key={nom}
            fill="none"
            strokeWidth="3"
            style={{ stroke: COULEURS[i % COULEURS.length] }}
            points={xs.map((x, k) => `${sx(x)},${sy(data[nom][k])}`).join(' ')}
          />
        ))}
      </svg>
      <div className="flou-legend">
        {series.map((nom, i) => (
          <span key={nom}>
            <i style={{ background: COULEURS[i % COULEURS.length] }} />
            {nom}
          </span>
        ))}
      </div>
    </figure>
  )
}

function DegreCell({ ev }) {
  if (!ev || ev.statut !== 'ok') return <span className="grade-none">Données insuffisantes</span>
  return (
    <div className="flou-degre">
      <strong>{ev.degre.toFixed(2)}</strong>
      <div className="flou-bar">
        <span style={{ width: `${Math.min(100, Math.max(0, ev.degre))}%` }} />
      </div>
      <span className="flou-interp">{ev.interpretation}</span>
    </div>
  )
}

function SystemeView({ systeme }) {
  const [spec, setSpec] = useState('IA')
  const info = systeme.specialites[spec]
  const regles = systeme.regles[spec] || []

  return (
    <>
      <h4>Fonctions d’appartenance</h4>
      <p className="panel-hint">Chaque variable est découpée en ensembles flous triangulaires, comme dans le TD4.</p>
      <div className="flou-charts">
        <Courbe titre="Notes (algo, prog, maths) sur 20" data={systeme.courbes.note} xLabel="note" />
        <Courbe titre="Intérêt (0 = non coché, 1 = coché)" data={systeme.courbes.interet} xLabel="intérêt" />
        <Courbe titre="Adéquation (0 à 100)" data={systeme.courbes.sortie} xLabel="adéquation" />
      </div>

      <h4>Règles par spécialité</h4>
      <div className="flou-tabs">
        {SPEC_ORDER.map((code) => (
          <button
            key={code}
            type="button"
            className={spec === code ? 'flou-tab flou-tab-active' : 'flou-tab'}
            onClick={() => setSpec(code)}
          >
            {code}
          </button>
        ))}
      </div>
      <p className="panel-hint">
        {info.label} · principale : {systeme.noms_variables[info.principale]} · secondaire :{' '}
        {systeme.noms_variables[info.secondaire]} · intérêt pour la spécialité
      </p>
      <div className="admin-table-wrap">
        <table className="admin-table">
          <thead>
            <tr>
              <th>Règle</th>
              <th>Condition</th>
              <th>Adéquation</th>
            </tr>
          </thead>
          <tbody>
            {regles.map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td>
                <td>{r.texte}</td>
                <td>{r.sortie}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

function texteResultat(resultat) {
  if (!resultat) return '—'
  if (resultat.statut === 'aucun_choix') return 'Aucun choix'
  if (resultat.statut === 'en_attente') return 'Notes manquantes'
  return resultat.label_recommandee ?? 'Aucune spécialité'
}

function DetailEtudiant({ evaluations }) {
  return (
    <div className="flou-detail">
      {evaluations.map((ev) => (
        <div key={ev.code} className="flou-detail-bloc">
          <strong>
            {ev.label} ({ev.code})
          </strong>
          {ev.statut !== 'ok' ? (
            <p className="panel-note">Information manquante : {(ev.manquantes || []).join(', ')}.</p>
          ) : (
            <>
              <p className="panel-hint">
                Degré : {ev.degre.toFixed(2)} / 100 · {ev.interpretation}
              </p>
              <ul className="flou-rules">
                {ev.regles_activees.map((r) => (
                  <li key={r.id}>
                    <b>{r.id}</b> (force {r.force}) : {r.texte}
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      ))}
    </div>
  )
}

function EtudiantsView({ etudiants }) {
  const [ouvert, setOuvert] = useState(null)

  if (etudiants.length === 0) {
    return <p className="panel-note">Aucun étudiant inscrit pour le moment.</p>
  }

  return (
    <div className="lc-card">
      <h2>Tableau récapitulatif</h2>
      <p className="lc-sub">Clique sur une ligne pour voir le détail du calcul.</p>
      <div className="lc-table-wrap">
        <table>
          <thead>
            <tr>
              <th>Étudiant</th>
              <th>Algo</th>
              <th>Prog</th>
              <th>Maths</th>
              <th>Choix</th>
              {SPEC_ORDER.map((code) => (
                <th key={code}>{code}</th>
              ))}
              <th>Résultat final</th>
            </tr>
          </thead>
          <tbody>
            {etudiants.map((e) => {
              const parCode = Object.fromEntries(e.evaluations.map((ev) => [ev.code, ev]))
              const ligneOuverte = ouvert === e.id
              return (
                <Fragment key={e.id}>
                  <tr
                    className={ligneOuverte ? 'is-click is-selected' : 'is-click'}
                    onClick={() => setOuvert(ligneOuverte ? null : e.id)}
                  >
                    <td>{`${e.prenom ?? ''} ${e.nom ?? ''}`.trim() || '—'}</td>
                    <td>{valeur(e.notes.algo)}</td>
                    <td>{valeur(e.notes.prog)}</td>
                    <td>{valeur(e.notes.maths)}</td>
                    <td className={e.choix ? 'is-true' : ''}>{e.choix ?? 'Aucun'}</td>
                    {SPEC_ORDER.map((code) => {
                      const ev = parCode[code]
                      return (
                        <td key={code} className={e.choix === code ? 'is-true' : ''}>
                          {ev && ev.statut === 'ok' ? ev.degre.toFixed(2) : '—'}
                        </td>
                      )
                    })}
                    <td className={e.resultat_final?.recommandee ? 'is-true' : ''}>
                      {texteResultat(e.resultat_final)}
                    </td>
                  </tr>
                  {ligneOuverte && (
                    <tr>
                      <td colSpan={SPEC_ORDER.length + 6}>
                        <DetailEtudiant evaluations={e.evaluations} />
                      </td>
                    </tr>
                  )}
                </Fragment>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function ResultatCarte({ ev, meilleure }) {
  return (
    <div className={meilleure ? 'flou-result flou-result-best' : 'flou-result'}>
      <strong>
        {ev.label} ({ev.code})
      </strong>
      <DegreCell ev={ev} />
      {ev.statut === 'ok' && (
        <ul className="flou-rules">
          {ev.regles_activees.map((r) => (
            <li key={r.id}>
              <b>{r.id}</b> (force {r.force}) : {r.texte}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function SimulateurView({ token, apiUrl }) {
  const [notes, setNotes] = useState({ algo: '', prog: '', maths: '' })
  const [choix, setChoix] = useState('')
  const [resultat, setResultat] = useState(null)
  const [erreur, setErreur] = useState(null)
  const [envoi, setEnvoi] = useState(false)

  async function calculer() {
    setEnvoi(true)
    setErreur(null)
    const corps = {
      algo: toNum(notes.algo),
      prog: toNum(notes.prog),
      maths: toNum(notes.maths),
      choix: choix || null,
    }
    try {
      const reponse = await fetch(`${apiUrl}/admin/flou/simuler`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify(corps),
      })
      const data = await reponse.json().catch(() => ({}))
      if (reponse.status === 401) throw new Error('Session expirée. Reconnecte-toi.')
      if (!reponse.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Erreur serveur.')
      setResultat(data)
    } catch (e) {
      setResultat(null)
      setErreur(e instanceof TypeError ? 'Serveur injoignable. Vérifie que le backend est lancé.' : e.message)
    } finally {
      setEnvoi(false)
    }
  }

  return (
    <div>
      <h4>Simulateur</h4>
      <p className="panel-hint">
        Saisis les notes (0 à 20) et choisis une seule spécialité. Une note manquante empêche le résultat.
      </p>

      <div className="flou-form">
        {Object.keys(LIBELLES_NOTES).map((cle) => (
          <label key={cle}>
            {LIBELLES_NOTES[cle]}
            <input
              type="number"
              min="0"
              max="20"
              step="0.5"
              value={notes[cle]}
              onChange={(ev) => setNotes({ ...notes, [cle]: ev.target.value })}
            />
          </label>
        ))}
      </div>

      <div className="flou-checks">
        {SPEC_ORDER.map((code) => (
          <label key={code}>
            <input
              type="radio"
              name="simulateur-choix"
              checked={choix === code}
              onChange={() => setChoix(code)}
            />
            {code}
          </label>
        ))}
      </div>

      <button type="button" className="primary-btn" onClick={calculer} disabled={envoi}>
        {envoi ? 'Calcul…' : 'Calculer'}
      </button>

      {erreur && <p className="status-error">{erreur}</p>}

      {resultat && (
        <>
          <p className="panel-hint">
            {resultat.decision.recommandee
              ? `Résultat final : ${resultat.decision.label_recommandee} (${resultat.decision.recommandee})`
              : resultat.decision.statut === 'en_attente'
                ? 'Note requise manquante : résultat non calculé.'
                : resultat.decision.statut === 'aucun_choix'
                  ? 'Choisis une spécialité pour obtenir un résultat.'
                  : 'Aucune spécialité recommandée avec ces informations.'}
          </p>
          <p className="panel-note">{resultat.decision.message}</p>
          <div className="flou-result-grid">
            {resultat.evaluations.map((ev) => (
              <ResultatCarte
                key={ev.code}
                ev={ev}
                meilleure={resultat.decision.recommandee === ev.code}
              />
            ))}
          </div>
        </>
      )}
    </div>
  )
}

export default function FlouPanel({ token, apiUrl }) {
  const [vue, setVue] = useState('systeme')
  const [systeme, setSysteme] = useState(null)
  const [etudiants, setEtudiants] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    const headers = { Authorization: `Bearer ${token}` }
    async function load() {
      try {
        const [r1, r2] = await Promise.all([
          fetch(`${apiUrl}/admin/flou/systeme`, { headers }),
          fetch(`${apiUrl}/admin/flou/etudiants`, { headers }),
        ])
        if (r1.status === 401 || r2.status === 401) throw new Error('Session expirée. Reconnecte-toi.')
        if (r1.status === 403) throw new Error('Cet espace est réservé à l’administrateur.')
        if (!r1.ok || !r2.ok) throw new Error('Erreur serveur.')
        const d1 = await r1.json()
        const d2 = await r2.json()
        if (!cancelled) {
          setSysteme(d1)
          setEtudiants(d2)
        }
      } catch (e) {
        if (!cancelled) {
          setError(e instanceof TypeError ? 'Serveur injoignable. Vérifie que le backend est lancé.' : e.message)
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    load()
    return () => {
      cancelled = true
    }
  }, [token, apiUrl])

  const complets = etudiants.filter((e) => Object.values(e.notes).every((v) => v != null)).length
  const avecChoix = etudiants.filter((e) => e.interets.length > 0).length

  return (
    <div className="panel-body flou-panel">
      <h3>Logique Floue</h3>
      <p className="panel-hint">
        Degré d’adéquation (0 à 100) entre le profil d’un étudiant et chaque spécialité, calculé par un système flou
        de type Mamdani. Ce sont des recommandations, pas des décisions d’admission.
      </p>

      {error && <p className="status-error">{error}</p>}
      {loading && <p className="panel-note">Chargement…</p>}

      {!loading && !error && systeme && (
        <>
          <div className="admin-stats">
            <div className="admin-stat">
              <span className="admin-stat-value">{etudiants.length}</span>
              <span className="admin-stat-label">Étudiants inscrits</span>
            </div>
            <div className="admin-stat">
              <span className="admin-stat-value">{complets}</span>
              <span className="admin-stat-label">Notes complètes</span>
            </div>
            <div className="admin-stat">
              <span className="admin-stat-value">{avecChoix}</span>
              <span className="admin-stat-label">Avec un intérêt choisi</span>
            </div>
          </div>

          <div className="flou-tabs">
            {VUES.map((v) => (
              <button
                key={v.id}
                type="button"
                className={vue === v.id ? 'flou-tab flou-tab-active' : 'flou-tab'}
                onClick={() => setVue(v.id)}
              >
                {v.label}
              </button>
            ))}
          </div>

          {vue === 'systeme' && <SystemeView systeme={systeme} />}
          {vue === 'etudiants' && <EtudiantsView etudiants={etudiants} />}
          {vue === 'simulateur' && <SimulateurView token={token} apiUrl={apiUrl} />}
        </>
      )}
    </div>
  )
}
