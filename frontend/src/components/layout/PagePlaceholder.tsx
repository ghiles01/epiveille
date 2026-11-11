import type { ReactNode } from 'react'

interface PagePlaceholderProps {
  title: string
  description: string
  lot: string
  endpoints?: string[]
  files?: string[]
  children?: ReactNode
}

/** Page du squelette : ce qu'elle fera, et pour l'équipe, ce qu'il reste à coder. */
export function PagePlaceholder({
  title,
  description,
  lot,
  endpoints = [],
  files = [],
  children,
}: PagePlaceholderProps) {
  return (
    <section className="page">
      <header className="page-header">
        <h1>{title}</h1>
        <span className="badge">{lot}</span>
      </header>
      <p className="muted">{description}</p>
      {children}
      {(endpoints.length > 0 || files.length > 0) && (
        <details className="page-todo">
          <summary>Pour l’équipe : ce qui reste à faire</summary>
          {endpoints.length > 0 && (
            <>
              <h2>Routes du backend</h2>
              <ul>
                {endpoints.map((endpoint) => (
                  <li key={endpoint}>
                    <code>{endpoint}</code>
                  </li>
                ))}
              </ul>
            </>
          )}
          {files.length > 0 && (
            <>
              <h2>Fichiers à compléter</h2>
              <ul>
                {files.map((file) => (
                  <li key={file}>
                    <code>{file}</code>
                  </li>
                ))}
              </ul>
            </>
          )}
        </details>
      )}
    </section>
  )
}
