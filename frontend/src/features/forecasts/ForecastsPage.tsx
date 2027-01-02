import { useSearchParams } from 'react-router'
import type { Forecast, ObservedWeek } from '../../api/types'
import { ApiStatus } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { useApi } from '../../hooks/useApi'
import { ForecastChart } from './ForecastChart'
import './forecasts.css'
import { formatRate, shortWeek } from './format'

const HISTORY_WEEKS = 20
const DEFAULT_REGION = '84'

/** Prévisions à 1 et 2 semaines (T3). La région choisie est dans l'adresse : ?region=84. */
export function ForecastsPage() {
  const [params, setParams] = useSearchParams()
  const { data, error, loading } = useApi<Forecast[]>('/forecasts')

  const forecasts = data ?? []
  const names = new Map(forecasts.map((f) => [f.regionCode, f.regionName]))
  const regions = [...names].sort((a, b) => a[1].localeCompare(b[1], 'fr'))
  const code = [params.get('region'), DEFAULT_REGION].find((c) => c && names.has(c)) ?? regions[0]?.[0]

  return (
    <section className="page">
      <header className="page-header">
        <h1>Prévisions</h1>
      </header>
      <p className="muted">
        Niveau prévu des passages aux urgences pour grippe, à 1 et 2 semaines, avec son intervalle.
      </p>
      <ApiStatus loading={loading} error={error} />
      {data && !code && (
        <p>Aucune prévision pour l’instant. Elles sont calculées chaque lundi par le cycle de la semaine.</p>
      )}
      {code && (
        <>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="forecast-region">Région</label>
              <select
                id="forecast-region"
                value={code}
                onChange={(e) => setParams({ region: e.target.value }, { replace: true })}
              >
                {regions.map(([value, name]) => (
                  <option key={value} value={value}>{name}</option>
                ))}
              </select>
            </div>
          </div>
          <RegionForecast
            code={code}
            name={names.get(code) ?? code}
            forecasts={forecasts.filter((f) => f.regionCode === code)}
          />
        </>
      )}
    </section>
  )
}

interface Row {
  week: string
  kind: string
  value: number
  interval: string
}

function RegionForecast({ code, name, forecasts }: { code: string; name: string; forecasts: Forecast[] }) {
  const { data, error, loading } = useApi<ObservedWeek[]>(
    `/forecasts/history?region=${encodeURIComponent(code)}&weeks=${HISTORY_WEEKS}`,
  )
  const ahead = [...forecasts].sort((a, b) => a.horizonWeeks - b.horizonWeeks)
  const rows: Row[] = [
    ...[...ahead].reverse().map((f) => ({
      week: f.week, kind: 'Prévu', value: f.value, interval: `${formatRate(f.lower)} – ${formatRate(f.upper)}`,
    })),
    ...[...(data ?? [])].reverse().map((h) => ({ week: h.week, kind: 'Observé', value: h.value, interval: '—' })),
  ]

  return (
    <>
      <div className="metrics">
        {ahead.map((f) => (
          <div key={f.horizonWeeks} className="metric">
            <span className="metric-label">
              Dans {f.horizonWeeks} semaine{f.horizonWeeks > 1 ? 's' : ''} ({shortWeek(f.week)})
            </span>
            <span className="metric-value">{formatRate(f.value)}</span>
            <span className="metric-help">entre {formatRate(f.lower)} et {formatRate(f.upper)}</span>
          </div>
        ))}
      </div>
      <ApiStatus loading={loading} error={error} />
      {data && (
        <>
          <ForecastChart region={name} history={data} forecasts={ahead} />
          {ahead[0] && (
            <p className="muted">
              Prévision faite depuis la semaine {shortWeek(ahead[0].originWeek)}, avec le modèle{' '}
              {ahead[0].modelVersion}. C’est une estimation&nbsp;: la vraie valeur peut sortir de l’intervalle.
            </p>
          )}
          <h2>Les chiffres</h2>
          <DataTable
            rows={rows}
            rowKey={(r) => `${r.kind}-${r.week}`}
            columns={[
              { header: 'Semaine', render: (r) => r.week },
              { header: 'Type', render: (r) => r.kind },
              { header: 'Taux pour 100 000 passages', render: (r) => formatRate(r.value) },
              { header: 'Intervalle à 80 %', render: (r) => r.interval },
            ]}
          />
        </>
      )}
    </>
  )
}
