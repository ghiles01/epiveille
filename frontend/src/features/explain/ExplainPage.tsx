import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { AlgorithmsTable } from '../../components/AlgorithmsTable'

export function ExplainPage() {
  return (
    <PagePlaceholder
      title="Explicabilité"
      description="Pourquoi le modèle donne ce résultat : importance des variables, SHAP, ALE, contrefactuels."
      lot="lot 2"
      endpoints={['GET /api/algorithms?family=explain', 'POST /api/explain']}
      files={['ml-service/src/epiveille_ml/explain/']}
    >
      <AlgorithmsTable family="explain" />
    </PagePlaceholder>
  )
}
