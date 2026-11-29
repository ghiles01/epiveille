import { useState } from 'react'
import type { FormEvent } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router'
import type { Role } from '../../auth/AuthContext'
import { useAuth } from '../../auth/AuthContext'
import { Logo } from '../brand/Logo'
import { Icon } from '../ui/Icon'
import type { IconName } from '../ui/Icon'

const ROLE_LABELS: Record<Role, string> = {
  USER: 'Utilisateur',
  EXPERT: 'Expert',
  ADMIN: 'Administrateur',
}

interface NavItem {
  to: string
  label: string
  icon: IconName
  roles?: Role[]
}

/** Le menu. Pour ajouter une page : une ligne ici et une Route dans App.tsx. */
const SECTIONS: { title: string; items: NavItem[] }[] = [
  { title: '', items: [{ to: '/', label: 'Tableau de bord', icon: 'home' }] },
  {
    title: 'Épidémie',
    items: [
      { to: '/forecasts', label: 'Prévisions', icon: 'forecast' },
      { to: '/alerts', label: 'Alertes', icon: 'bell' },
    ],
  },
  {
    title: 'Atelier',
    items: [
      { to: '/workshop', label: 'Parcours guidé', icon: 'compass' },
      { to: '/datasets', label: 'Jeux de données', icon: 'database' },
      { to: '/exploration', label: 'Exploration', icon: 'explore' },
      { to: '/preprocessing', label: 'Prétraitement', icon: 'sliders' },
      { to: '/training', label: 'Classification et régression', icon: 'target' },
      { to: '/clustering', label: 'Clustering', icon: 'clusters' },
      { to: '/rules', label: 'Règles d’association', icon: 'rules' },
      { to: '/anomalies', label: 'Anomalies', icon: 'anomaly' },
      { to: '/explain', label: 'Explicabilité', icon: 'bulb' },
      { to: '/query', label: 'Interroger les données', icon: 'terminal' },
      { to: '/reports', label: 'Rapports', icon: 'report' },
    ],
  },
  {
    title: 'Cycle de vie',
    items: [
      { to: '/models', label: 'Modèles', icon: 'models' },
      { to: '/monitoring', label: 'Surveillance', icon: 'pulse' },
    ],
  },
  { title: 'Assistant', items: [{ to: '/assistant', label: 'Assistant', icon: 'chat' }] },
  {
    title: 'Administration',
    items: [{ to: '/admin', label: 'Comptes', icon: 'users', roles: ['ADMIN'] }],
  },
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
        <p className="brand">
          <Logo size={36} />
        </p>
        <nav aria-label="Menu principal">
          {visible.map((section) => (
            <div key={section.title || 'accueil'} className="nav-section">
              {section.title && <p className="nav-title">{section.title}</p>}
              {section.items.map((item) => (
                <NavLink key={item.to} to={item.to} end={item.to === '/'} className="nav-link">
                  <Icon name={item.icon} />
                  {item.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <button type="button" className="nav-link nav-logout" onClick={logout}>
          <Icon name="logout" />
          Se déconnecter
        </button>
      </aside>
      <div className="content">
        <header className="topbar">
          <PageSearch items={visible.flatMap((section) => section.items)} />
          <div className="user-chip">
            <span className="user-name">
              {user.fullName}
              <small>{ROLE_LABELS[user.role]}</small>
            </span>
            <span className="avatar" aria-hidden="true">
              {initials(user.fullName)}
            </span>
          </div>
        </header>
        <main>
          <Outlet />
        </main>
      </div>
    </div>
  )
}

/** Recherche d'une page par son nom : on tape quelques lettres, on choisit, on y va. */
function PageSearch({ items }: { items: NavItem[] }) {
  const navigate = useNavigate()
  const [query, setQuery] = useState('')

  function go(label: string): boolean {
    const target = items.find((item) => item.label.toLowerCase() === label.trim().toLowerCase())
    if (!target) return false
    navigate(target.to)
    setQuery('')
    return true
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = query.trim().toLowerCase()
    const first = items.find((item) => item.label.toLowerCase().includes(text))
    if (text && first) go(first.label)
  }

  return (
    <form className="search" role="search" onSubmit={handleSubmit}>
      <Icon name="search" size={18} />
      <input
        type="search"
        list="pages"
        placeholder="Aller à une page…"
        aria-label="Aller à une page"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value)
          go(e.target.value)
        }}
      />
      <datalist id="pages">
        {items.map((item) => (
          <option key={item.to} value={item.label} />
        ))}
      </datalist>
    </form>
  )
}

/** Les initiales affichées dans la pastille : « Utilisateur de test » donne « UT ». */
function initials(fullName: string): string {
  const letters = fullName
    .split(/\s+/)
    .filter((word) => word.length > 2)
    .map((word) => word[0]?.toUpperCase())
  return letters.slice(0, 2).join('') || '?'
}
