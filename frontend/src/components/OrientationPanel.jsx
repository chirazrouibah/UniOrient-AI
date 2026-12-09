import { useEffect, useState } from 'react'
import './OrientationPanel.css'

// Tableau admin : notes par spécialité, moyennes, éligibilité, choix et spécialité finale
const ORDRE = ['IA', 'GL', 'CYS']

const LIBELLE_RAISON = {
  choix_respecte: 'Choix respecté (éligible)',
  unique_eligible: 'Seule spécialité éligible',
  meilleure_eligible: 'Choix non éligible : meilleure moyenne parmi les éligibles',
  aucune_eligible: 'Aucune éligible : meilleure moyenne (choix ignoré)',
  en_attente: 'Notes manquantes',
}

function formaterNombre(valeur) {
  if (valeur === null || valeur === undefined) return '—'
  return String(valeur).replace('.', ',')
}

function formaterMoyenne(valeur) {
  if (valeur === null || valeur === undefined) return '—'
  return valeur.toFixed(2).replace('.', ',')
}

function errorText(response, data) {
  if (response.status === 401) return 'Ta session a expiré. Déconnecte-toi et reconnecte-toi.'
  if (response.status === 403) return 'Cet espace est réservé à l’administrateur.'
  return typeof data.detail === 'string' ? data.detail : 'Une erreur est survenue.'
}

function CelluleSpecialite({ detail }) {
  return (
    <td>
      <div>
        {detail.matieres[0]} : {formaterNombre(detail.notes[0])} · {detail.matieres[1]} :{' '}
        {formaterNombre(detail.notes[1])}
      </div>
      <div>
        <strong>Moyenne {formaterMoyenne(detail.moyenne)}</strong> ·{' '}
        {detail.eligible ? 'éligible' : 'non éligible'}
      </div>
    </td>
  )
}

export default function OrientationPanel({ token, apiUrl }) {
  const [lignes, setLignes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false

    async function load() {
      setLoading(true)
      setError(null)
      try {
        const reponse = await fetch(`${apiUrl}/admin/orientation/etudiants`, {
          headers: { Authorization: `Bearer ${token}` },
        })
        const data = await reponse.json().catch(() => ({}))
        if (cancelled) return
        if (reponse.ok) {
          setLignes(data)
        } else {
          setError(errorText(reponse, data))
        }
      } catch (err) {
        if (!cancelled) setError('Serveur injoignable. Vérifie que le backend est lancé.')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    load()
    return () => {
      cancelled = true
    }
  }, [token, apiUrl])

  if (loading) {
    return (
      <div className="panel-body">
        <p className="panel-note">Chargement…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="panel-body">
        <p className="status-error">{error}</p>
      </div>
    )
  }

  const complets = lignes.filter((l) => l.statut !== 'en_attente')
  const incomplets = lignes.filter((l) => l.statut === 'en_attente')

  return (
    <div className="panel-body orientation-panel">
      <h3>Spécialité finale des étudiants</h3>
      <p className="panel-hint">
        Une spécialité est éligible si sa moyenne (deux matières) est strictement supérieure à 10. Le
        choix de l’étudiant n’est respecté que s’il est éligible. Ce résultat est une orientation, pas
        une décision d’admission académique.
      </p>

      {lignes.length === 0 && <p className="panel-note">Aucun étudiant inscrit pour le moment.</p>}

      {complets.length > 0 && (
        <div className="admin-table-wrap">
          <table className="admin-table">
            <thead>
              <tr>
                <th>Étudiant</th>
                <th>Choix</th>
                <th>IA</th>
                <th>GL</th>
                <th>CYS</th>
                <th>Spécialité finale</th>
                <th>Raison</th>
              </tr>
            </thead>
            <tbody>
              {complets.map((l) => (
                <tr key={l.id}>
                  <td>
                    <span className="stu-name">{[l.prenom, l.nom].filter(Boolean).join(' ') || l.matricule}</span>
                    <br />
                    <small>{l.matricule}</small>
                  </td>
                  <td>{l.label_choix ?? 'Aucun choix'}</td>
                  {ORDRE.map((code) => (
                    <CelluleSpecialite key={code} detail={l.details[code]} />
                  ))}
                  <td>
                    <strong>{l.label_finale}</strong>
                    {l.egalite?.length > 1 && (
                      <div className="panel-note">Égalité : {l.egalite.join(', ')}</div>
                    )}
                  </td>
                  <td>{LIBELLE_RAISON[l.raison] ?? l.raison}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {incomplets.length > 0 && (
        <>
          <h4>Dossiers incomplets (aucune spécialité attribuée)</h4>
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Étudiant</th>
                  <th>Choix</th>
                  <th>Notes manquantes</th>
                </tr>
              </thead>
              <tbody>
                {incomplets.map((l) => (
                  <tr key={l.id}>
                    <td>
                      <span className="stu-name">{[l.prenom, l.nom].filter(Boolean).join(' ') || l.matricule}</span>
                      <br />
                      <small>{l.matricule}</small>
                    </td>
                    <td>{l.label_choix ?? 'Aucun choix'}</td>
                    <td>{l.manquantes.join(', ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
