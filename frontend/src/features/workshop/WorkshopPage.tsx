import { Link } from 'react-router'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'

const STEPS = [
  { to: '/datasets', label: 'Choisir ou importer un jeu de données' },
  { to: '/exploration', label: 'L’explorer' },
  { to: '/preprocessing', label: 'Le préparer (recette de prétraitement)' },
  { to: '/training', label: 'Choisir une méthode et ses réglages' },
  { to: '/explain', label: 'Comprendre le résultat' },
  { to: '/reports', label: 'Générer le rapport' },
  { to: '/models', label: 'Mettre le modèle en production' },
]

export function WorkshopPage() {
  return (
    <PagePlaceholder
      title="Parcours guidé"
      description="Toute la chaîne d’analyse, de l’import au rapport, sans écrire de code."
      lot="lot 6"
      files={['frontend/src/features/workshop/WorkshopPage.tsx']}
    >
      <ol className="steps">
        {STEPS.map((step) => (
          <li key={step.to}>
            <Link to={step.to}>{step.label}</Link>
          </li>
        ))}
      </ol>
    </PagePlaceholder>
  )
}
