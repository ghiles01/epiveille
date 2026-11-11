import { NavLink, Outlet } from 'react-router'
import type { Role } from '../../auth/AuthContext'
import { useAuth } from '../../auth/AuthContext'

const ROLE_LABELS: Record<Role, string> = {
  USER: 'Utilisateur',
  EXPERT: 'Expert',
  ADMIN: 'Administrateur',
}

interface NavItem {
  to: string
  label: string
  roles?: Role[]
}

/** Le menu. Pour ajouter une page : une ligne ici et une Route dans App.tsx. */
const SECTIONS: { title: string; items: NavItem[] }[] = [
  { title: '', items: [{ to: '/', label: 'Tableau de bord' }] },
  {
    title: 'Épidémie',
    items: [
      { to: '/forecasts', label: 'Prévisions' },
      { to: '/alerts', label: 'Alertes' },
    ],
  },
  {
    title: 'Atelier',
    items: [
      { to: '/workshop', label: 'Parcours guidé' },
      { to: '/datasets', label: 'Jeux de données' },
      { to: '/exploration', label: 'Exploration' },
      { to: '/preprocessing', label: 'Prétraitement' },
      { to: '/training', label: 'Classification et régression' },
      { to: '/clustering', label: 'Clustering' },
      { to: '/rules', label: 'Règles d’association' },
      { to: '/anomalies', label: 'Anomalies' },
      { to: '/explain', label: 'Explicabilité' },
      { to: '/query', label: 'Interroger les données' },
      { to: '/reports', label: 'Rapports' },
    ],
  },
  {
    title: 'Cycle de vie',
    items: [
      { to: '/models', label: 'Modèles' },
      { to: '/monitoring', label: 'Surveillance' },
    ],
  },
  { title: 'Assistant', items: [{ to: '/assistant', label: 'Assistant' }] },
  { title: 'Administration', items: [{ to: '/admin', label: 'Comptes', roles: ['ADMIN'] }] },
]

export function Layout() {
  const { user, logout } = useAuth()
  if (!user) return null

  const visible = SECTIONS.map((section) => ({
    ...section,
    items: section.items.filter((item) => !item.roles || item.roles.includes(user.role)),
  })).filter((section) => section.items.length > 0)

  return (
    <div className="layout">
      <aside className="sidebar">
        <p className="brand">EpiVeille</p>
        <nav aria-label="Menu principal">
          {visible.map((section) => (
            <div key={section.title || 'accueil'} className="nav-section">
              {section.title && <p className="nav-title">{section.title}</p>}
              {section.items.map((item) => (
                <NavLink key={item.to} to={item.to} end={item.to === '/'} className="nav-link">
                  {item.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
      </aside>
      <div className="content">
        <header className="topbar">
          <span>
            {user.fullName} · {ROLE_LABELS[user.role]}
          </span>
          <button type="button" onClick={logout}>
            Se déconnecter
          </button>
        </header>
        <main>
          <Outlet />
        </main>
      </div>
    </div>
  )
}
