/** Appels à l'API du backend. Le jeton est ajouté automatiquement. */

const TOKEN_KEY = 'epiveille.token'

/** Émis quand le backend refuse le jeton : AuthContext déconnecte alors l'utilisateur. */
export const UNAUTHORIZED_EVENT = 'epiveille:unauthorized'

export function getToken(): string | null {
  return sessionStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null): void {
  if (token) {
    sessionStorage.setItem(TOKEN_KEY, token)
  } else {
    sessionStorage.removeItem(TOKEN_KEY)
  }
}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

/** Message lisible renvoyé par le serveur (Spring : message, FastAPI : detail). */
async function serverMessage(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { message?: string; detail?: string }
    return body.message ?? body.detail ?? `Erreur ${response.status}`
  } catch {
    return `Erreur ${response.status}`
  }
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (!(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }
  const token = getToken()
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetch(`/api${path}`, { ...options, headers })
  if (response.status === 401) {
    setToken(null)
    window.dispatchEvent(new Event(UNAUTHORIZED_EVENT))
  }
  if (!response.ok) {
    throw new ApiError(response.status, await serverMessage(response))
  }
  if (response.status === 202 || response.status === 204) {
    return undefined as T
  }
  return response.json() as Promise<T>
}
