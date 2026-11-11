import { PagePlaceholder } from '../../components/layout/PagePlaceholder'

export function ExplorationPage() {
  return (
    <PagePlaceholder
      title="Exploration"
      description="Profil du jeu de données, statistiques, graphiques, corrélations et avertissements automatiques."
      lot="lot 1"
      endpoints={['GET /api/datasets/{id}/profile']}
      files={['ml-service/src/epiveille_ml/exploration/', 'frontend/src/features/exploration/ExplorationPage.tsx']}
    />
  )
}
