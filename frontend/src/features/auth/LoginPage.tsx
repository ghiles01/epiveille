import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/client'
import { useAuth } from '../../auth/AuthContext'
import { Logo } from '../../components/brand/Logo'

export function LoginPage() {
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await login(email, password)
    } catch (e) {
      setError(
        e instanceof ApiError && e.status === 401
          ? 'E-mail ou mot de passe incorrect.'
          : 'Connexion impossible pour le moment. Réessayez dans un instant.',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="login">
      <section className="login-hero" aria-hidden="true">
        <Logo variant="dark" size={48} />
        <div>
          <h2>Voir venir la grippe, région par région.</h2>
          <p>
            Des prévisions à une et deux semaines, mises à jour chaque semaine à partir des données
            du réseau Sentinelles et de Santé publique France.
          </p>
          <ul>
            <li>Prévisions avec leur incertitude</li>
            <li>Alertes validées par un expert</li>
            <li>Atelier d’analyse et assistant</li>
          </ul>
        </div>
        <small>Projet Machine Learning &amp; MLOps — M2 Data Science, Lyon 1</small>
      </section>
      <div className="login-form-wrap">
        <form className="login-card" onSubmit={handleSubmit}>
          <div className="login-logo-mobile">
            <Logo size={44} tagline />
          </div>
          <h1>Connexion</h1>
          <p>Connectez-vous pour accéder à la plateforme.</p>

          <label>
            E-mail
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="username"
              required
            />
          </label>

          <label>
            Mot de passe
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </label>

          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}

          <button type="submit" disabled={submitting}>
            {submitting ? 'Connexion…' : 'Se connecter'}
          </button>
        </form>
      </div>
    </main>
  )
}
