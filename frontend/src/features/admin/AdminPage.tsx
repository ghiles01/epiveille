import { ApiStatus } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface UserSummary {
  id: number
  email: string
  fullName: string
  role: string
  enabled: boolean
  createdAt: string
}

export function AdminPage() {
  const { data, error, loading } = useApi<UserSummary[]>('/admin/users')
  return (
    <PagePlaceholder
      title="Comptes"
      description="Les comptes de la plateforme. Réservé aux administrateurs."
      lot="lot 6"
      endpoints={['GET /api/admin/users']}
      files={['backend/src/main/java/fr/epiveille/user/UserAdminController.java']}
    >
      <ApiStatus loading={loading} error={error} />
      {data && (
        <DataTable
          rows={data}
          rowKey={(u) => u.id}
          columns={[
            { header: 'Nom', render: (u) => u.fullName },
            { header: 'E-mail', render: (u) => u.email },
            { header: 'Rôle', render: (u) => u.role },
            { header: 'Actif', render: (u) => (u.enabled ? 'Oui' : 'Non') },
            { header: 'Créé le', render: (u) => new Date(u.createdAt).toLocaleDateString('fr-FR') },
          ]}
        />
      )}
    </PagePlaceholder>
  )
}
