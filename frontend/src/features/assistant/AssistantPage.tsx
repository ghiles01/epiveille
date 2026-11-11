import { PagePlaceholder } from '../../components/layout/PagePlaceholder'

export function AssistantPage() {
  return (
    <PagePlaceholder
      title="Assistant"
      description="Poser une question sur l’épidémie ou sur les données. L’assistant s’appuie uniquement sur les résultats des modèles."
      lot="lot 5"
      endpoints={['POST /api/chat', 'POST /api/chat/{conversationId}/feedback']}
      files={['backend/src/main/java/fr/epiveille/agent/', 'frontend/src/features/assistant/AssistantPage.tsx']}
    />
  )
}
