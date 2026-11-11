import { PagePlaceholder } from '../../components/layout/PagePlaceholder'

export function ReportsPage() {
  return (
    <PagePlaceholder
      title="Rapports"
      description="Rapport d’une analyse : données, prétraitement, méthode, mesures et explications, exporté en PDF."
      lot="lot 5"
      endpoints={['POST /api/reports', 'GET /api/reports/{id}/pdf']}
      files={['backend/src/main/java/fr/epiveille/report/']}
    />
  )
}
