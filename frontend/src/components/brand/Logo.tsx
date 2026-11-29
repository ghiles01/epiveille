/**
 * Logo d'EpiVeille (charte graphique, section 1).
 *
 * L'icône : une courbe d'épidémie (blanc), sa prévision en pointillés et le point visé (accent).
 * Couleurs fixes de la charte : le logo ne change pas avec le thème de l'interface.
 */

const FOND = '#145374'
const ACCENT = '#5eead4'

interface LogoIconProps {
  size?: number
  /** Ajoute un fin contour clair, pour mieux détacher l'icône sur fond sombre. */
  outlined?: boolean
}

export function LogoIcon({ size = 40, outlined = false }: LogoIconProps) {
  return (
    <svg
      className="logo-icon"
      width={size}
      height={size}
      viewBox="0 0 120 120"
      aria-hidden="true"
      focusable="false"
    >
      <rect width="120" height="120" rx="30" fill={FOND} />
      {outlined && (
        <rect x="1" y="1" width="118" height="118" rx="29" fill="none" stroke="#fff" strokeOpacity="0.12" strokeWidth="2" />
      )}
      <line x1="20" y1="94" x2="100" y2="94" stroke="#fff" strokeOpacity="0.3" strokeWidth="3" strokeLinecap="round" />
      <path d="M64 50 Q80 31 97 18 L97 46 Q80 50 64 50 Z" fill={ACCENT} fillOpacity="0.28" />
      <path
        d="M20 86 C32 86 38 82 44 72 C50 62 56 52 64 50"
        fill="none"
        stroke="#fff"
        strokeWidth="7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M64 50 C74 47 82 41 90 34"
        fill="none"
        stroke={ACCENT}
        strokeWidth="7"
        strokeLinecap="round"
        strokeDasharray="0.1 11"
      />
      <circle cx="96" cy="31" r="12" fill="none" stroke={ACCENT} strokeOpacity="0.45" strokeWidth="2.5" />
      <circle cx="96" cy="31" r="6.5" fill={ACCENT} />
    </svg>
  )
}

interface LogoProps {
  /** "light" sur fond clair (menu, formulaire), "dark" sur fond sombre (page de connexion). */
  variant?: 'light' | 'dark'
  size?: number
  tagline?: boolean
}

/** L'icône et le nom « EpiVeille », avec la devise en option. */
export function Logo({ variant = 'light', size = 40, tagline = false }: LogoProps) {
  return (
    <span className={`logo logo-${variant}`}>
      <LogoIcon size={size} outlined={variant === 'dark'} />
      <span className="logo-text">
        <span className="logo-name" style={{ fontSize: size * 0.6 }}>
          <span className="logo-epi">Epi</span>
          <span className="logo-veille">Veille</span>
        </span>
        {tagline && <span className="logo-tagline">Prévoir les épidémies, semaine après semaine</span>}
      </span>
    </span>
  )
}
