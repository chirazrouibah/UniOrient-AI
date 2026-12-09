// Données de la comparaison des trois approches (texte uniquement).
// Utilisées par ComparaisonPanel (onglet Comparaison) et ReportPanel (onglet Rapport).

export const APPROCHES = [
  { id: 'classique', label: 'Logique classique' },
  { id: 'defaut', label: 'Logique des défauts' },
  { id: 'floue', label: 'Logique floue' },
]

export const AXES = [
  {
    titre: 'Représentation',
    cellules: {
      classique: [
        'Faits et règles : 16 règles d’accès, 6 de recommandation.',
        'Chaînage avant, puis vérification par résolution.',
      ],
      defaut: [
        'Règles par défaut RD1 à RD6 : conclusion provisoire, sauf exception.',
        'Choix unique par RD7 à RD9 : intérêt, puis score, puis ordre IA, GL, CS.',
      ],
      floue: [
        'Trois entrées par spécialité : deux matières et l’intérêt.',
        '27 règles floues par spécialité, degré d’adéquation de 0 à 100.',
      ],
    },
  },
  {
    titre: 'Exceptions et notes manquantes',
    cellules: {
      classique: [
        'Pas d’exception : une conclusion obtenue n’est jamais retirée.',
        'Note manquante : aucune règle d’accès ne se déclenche.',
      ],
      defaut: [
        'Une exception vraie retire la conclusion provisoire.',
        'Note manquante dans une exception : hypothèse « aucune preuve contraire », signalée.',
      ],
      floue: [
        'Note requise manquante : résultat en attente.',
        'Choix refusé : la spécialité la plus adaptée aux notes est proposée.',
      ],
    },
  },
  {
    titre: 'Imprécision',
    cellules: {
      classique: ['Seuils nets : 9,99 est Faible, 10 est Moyen.'],
      defaut: ['Seuils nets, comme le classique (10 et 14).'],
      floue: ['Degrés entre 0 et 1 : 9/20 donne un degré d’accès de 0,9, sans accorder l’accès.'],
    },
  },
  {
    titre: 'Avantages et limites',
    cellules: {
      classique: [
        'Avantage : explicable et déterministe.',
        'Limite : effet de seuil (9,9 et 10 donnent des résultats opposés).',
      ],
      defaut: [
        'Avantage : gère les exceptions et les révisions ; donne toujours un choix ou aucun.',
        'Limite : conditions différentes du classique (voir ci-dessous).',
      ],
      floue: [
        'Avantage : degrés nuancés, pas de basculement brutal.',
        'Limite : règles écrites à la main ; une matière manquante bloque le résultat.',
      ],
    },
  },
  {
    titre: 'Conditions d’éligibilité (différences)',
    surligne: true,
    cellules: {
      classique: [
        'IA : Algorithmique, Programmation et Mathématiques ≥ 10, moyenne ≥ 10.',
        'GL et CS : Algorithmique et Programmation ≥ 10, moyenne ≥ 10.',
      ],
      defaut: [
        'IA (RD1) : Algorithmique et Mathématiques ≥ 10, moyenne ≥ 10. Programmation non demandée.',
        'GL (RD2) : identique au classique.',
        'CS (RD3) : Programmation ≥ 10, moyenne ≥ 10. Algorithmique non demandée.',
        'Recommandation (RD4 à RD6) : notes ≥ 14 dans les matières requises.',
      ],
      floue: [
        'IA : Algorithmique et Mathématiques ≥ 10. Pas de condition de moyenne.',
        'GL et CYS : Algorithmique et Programmation ≥ 10. Pas de condition de moyenne.',
      ],
    },
  },
]

// Note affichée sous le tableau : le classique n'affiche plus son ancien « Ajourné ».
export const NOTE_RESULTAT_CLASSIQUE =
  'Dans l’onglet classique, le résultat final affiché est la règle des moyennes de l’orientation (moyenne de deux matières > 10).'
