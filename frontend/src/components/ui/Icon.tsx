/**
 * Icônes au trait, dessinées pour EpiVeille (charte : style linéaire, simple).
 *
 * Utilisation : <Icon name="forecast" />. La couleur suit celle du texte (currentColor).
 * Pour en ajouter une : un nom et ses tracés (grille de 24 × 24) dans PATHS.
 */

const PATHS = {
  home: ['M3 11.5 12 4l9 7.5', 'M5.5 9.5V20h13V9.5', 'M10 20v-5.5h4V20'],
  forecast: ['M4 19h16', 'M4 15c3 0 4-6 7-6 2 0 3 2 5 2', 'M16 11l4-5', 'M20 6v3.5', 'M20 6h-3.5'],
  bell: ['M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15z', 'M10 20.5a2 2 0 0 0 4 0'],
  compass: ['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z', 'M15.5 8.5l-2 5-5 2 2-5z'],
  database: [
    'M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3z',
    'M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6',
    'M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3',
  ],
  explore: ['M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13z', 'M15.5 15.5 20 20', 'M8 12V10', 'M10.5 12V8', 'M13 12V9.5'],
  sliders: ['M4 7h10', 'M18 7h2', 'M16 5v4', 'M4 17h4', 'M12 17h8', 'M10 15v4'],
  target: ['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z', 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z', 'M12 11.5v1'],
  clusters: [
    'M7 5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z',
    'M17 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4z',
    'M9 14a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
    'M17.5 14.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4z',
  ],
  rules: ['M4 7h6', 'M4 12h6', 'M4 17h6', 'M14 12h6', 'M17 9l3 3-3 3', 'M10 7c2 0 2 5 4 5', 'M10 17c2 0 2-5 4-5'],
  anomaly: ['M12 4 3 19.5h18z', 'M12 10v4.5', 'M12 17v.5'],
  bulb: ['M9 17h6', 'M10 20.5h4', 'M8.5 14.5a6 6 0 1 1 7 0c-.6.5-1 1.2-1 2.5h-5c0-1.3-.4-2-1-2.5z'],
  terminal: ['M4 5h16v14H4z', 'M7.5 10l2.5 2-2.5 2', 'M12.5 14.5h4'],
  report: ['M6 3h8l4 4v14H6z', 'M14 3v4h4', 'M9 12h6', 'M9 15.5h6', 'M9 9h2'],
  models: ['M12 3 4 7.5v9L12 21l8-4.5v-9z', 'M4 7.5 12 12l8-4.5', 'M12 12v9'],
  pulse: ['M3 12h4l2.5-5 4 10 2.5-5H21'],
  chat: ['M4 5h16v11H9l-5 4z', 'M8 9.5h8', 'M8 12.5h5'],
  users: [
    'M9 4.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z',
    'M3 20c0-3.3 2.7-5.5 6-5.5s6 2.2 6 5.5',
    'M16 4.8a3.3 3.3 0 0 1 0 6.4',
    'M18 14.8c1.8.6 3 2.4 3 4.7',
  ],
  logout: ['M10 4H5v16h5', 'M14 8l4 4-4 4', 'M8.5 12H18'],
  search: ['M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13z', 'M15.5 15.5 20 20'],
  arrow: ['M5 12h14', 'M13 6l6 6-6 6'],
} satisfies Record<string, string[]>

export type IconName = keyof typeof PATHS

interface IconProps {
  name: IconName
  size?: number
}

export function Icon({ name, size = 20 }: IconProps) {
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {PATHS[name].map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  )
}
