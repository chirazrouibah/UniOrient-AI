import './ResultatOrientation.css'

// Résultat de la spécialité finale, affiché dans « Mes résultats » (aucune règle interne n'est montrée)
const NOMS = {
  IA: 'Intelligence Artificielle (IA)',
  GL: 'Génie Logiciel',
  CYS: 'Cybersécurité',
}
const ORDRE = ['IA', 'GL', 'CYS']

function formaterMoyenne(valeur) {
  if (valeur === null || valeur === undefined) return '—'
  return valeur.toFixed(2).replace('.', ',')
}

export default function ResultatOrientation({ resultat }) {
  if (!resultat) return null

  if (resultat.statut === 'en_attente') {
    return (
      <div className="empty-state orientation-result">
        <p>{resultat.message}</p>
        {resultat.manquantes?.length > 0 && (
          <p className="panel-note">Notes manquantes : {resultat.manquantes.join(', ')}.</p>
        )}
      </div>
    )
  }

  return (
    <div className="empty-state orientation-result">
      <p>Votre spécialité finale</p>
      <p className="resultat-final">{resultat.label_finale}</p>
      <p className="orientation-message">{resultat.message}</p>

      <div className="orientation-moyennes">
        {ORDRE.map((code) => (
          <div key={code} className="orientation-carte">
            <p className="orientation-nom">{NOMS[code]}</p>
            <p className="orientation-valeur">{formaterMoyenne(resultat.moyennes[code])}</p>
          </div>
        ))}
      </div>

      {resultat.label_choix && <p className="panel-note">Votre choix : {resultat.label_choix}</p>}
      <p className="panel-note">Ce sont des recommandations, pas une décision officielle d’admission.</p>
    </div>
  )
}
