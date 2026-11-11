import { PagePlaceholder } from '../../components/layout/PagePlaceholder'

export function QueryPage() {
  return (
    <PagePlaceholder
      title="Interroger les données"
      description="Trois modes : requête SQL, code Python, ou question en français traduite puis montrée avant exécution."
      lot="lot 5"
      endpoints={['POST /api/query/sql', 'POST /api/query/python', 'POST /api/query/natural']}
      files={['backend/src/main/java/fr/epiveille/query/', 'sandbox/runner.py', 'sandbox/ast_guard.py']}
    />
  )
}
