import { useAuth } from './auth/AuthContext'
import { LoginPage } from './features/auth/LoginPage'
import './App.css'

const ROLE_LABELS = {
  USER: 'Utilisateur',
  EXPERT: 'Expert',
  ADMIN: 'Administrateur',
} as const

export default function App() {
  const { user, loading, logout } = useAuth()

  if (loading) {
    return <p className="loading">Chargement…</p>
  }
  if (!user) {
    return <LoginPage />
  }

  return (
    <main className="home">
      <header className="home-header">
        <h1>EpiVeille</h1>
        <div>
          <span>
            {user.fullName} · {ROLE_LABELS[user.role]}
          </span>
          <button type="button" onClick={logout}>
            Se déconnecter
          </button>
        </div>
      </header>
      <p>Connexion réussie. Les pages de la plateforme arriveront ici.</p>
    </main>
  )
}
