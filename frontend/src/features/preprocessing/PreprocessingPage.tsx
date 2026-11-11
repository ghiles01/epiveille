import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { AlgorithmsTable } from '../../components/AlgorithmsTable'

export function PreprocessingPage() {
  return (
    <PagePlaceholder
      title="Prétraitement"
      description="Construire une recette : une suite d’étapes appliquées aux données, avec un aperçu avant et après."
      lot="lot 2"
      endpoints={['GET /api/preprocessing/steps', 'POST /api/preprocessing/preview']}
      files={['ml-service/src/epiveille_ml/preprocessing/steps/', 'ml-service/src/epiveille_ml/preprocessing/recipe.py']}
    >
      <AlgorithmsTable family="preprocessing" />
    </PagePlaceholder>
  )
}
