import { useState } from 'react'
import { AlgorithmsTable } from '../../components/AlgorithmsTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'

export function TrainingPage() {
  const [family, setFamily] = useState<'classification' | 'regression'>('classification')
  return (
    <PagePlaceholder
      title="Classification et régression"
      description="Choisir la variable à prédire, l’algorithme et ses réglages, ou laisser le mode automatique comparer."
      lot="lot 2"
      endpoints={['GET /api/algorithms?family=classification', 'POST /api/analyses', 'GET /api/analyses/{id}']}
      files={[
        'ml-service/src/epiveille_ml/ml/supervised/',
        'backend/src/main/java/fr/epiveille/analysis/AnalysisController.java',
      ]}
    >
      <div className="segmented" role="group" aria-label="Type de tâche">
        <button
          type="button"
          aria-pressed={family === 'classification'}
          onClick={() => setFamily('classification')}
        >
          Classification
        </button>
        <button type="button" aria-pressed={family === 'regression'} onClick={() => setFamily('regression')}>
          Régression
        </button>
      </div>
      <AlgorithmsTable family={family} />
    </PagePlaceholder>
  )
}
