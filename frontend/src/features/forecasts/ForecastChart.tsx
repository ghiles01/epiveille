import { area, line, max, scaleLinear, scaleUtc, utcParse } from 'd3'
import { useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import type { Forecast, ObservedWeek } from '../../api/types'
import { formatRate, shortWeek } from './format'

const WIDTH = 820
const HEIGHT = 340
const LEFT = 62
const RIGHT = 796
const TOP = 18
const BOTTOM = 292
/** Largeur d'un caractère de 13 px environ : sert à espacer les semaines de l'axe. */
const LABEL_WIDTH = 48

interface Point {
  week: string
  date: Date
  value: number
  lower: number
  upper: number
  predicted: boolean
}

const parseWeek = utcParse('%G-S%V-%u')
const dateOf = (week: string) => parseWeek(`${week}-1`) ?? new Date(NaN)

/** Sur un petit écran, le graphique défile : on l'ouvre sur les dernières semaines et la prévision. */
function showLatestWeeks(element: HTMLDivElement | null) {
  if (element) element.scrollLeft = element.scrollWidth
}

/**
 * La courbe d'une région : trait plein pour l'observé, pointillé pour le prévu, et une bande
 * pour l'intervalle à 80 %. Une seule couleur : c'est la même grandeur du début à la fin.
 */
export function ForecastChart({ region, history, forecasts }: {
  region: string
  history: ObservedWeek[]
  forecasts: Forecast[]
}) {
  const [active, setActive] = useState<number | null>(null)

  const observed: Point[] = history.map((h) => ({
    week: h.week, date: dateOf(h.week), value: h.value, lower: h.value, upper: h.value, predicted: false,
  }))
  const predicted: Point[] = forecasts
    .map((f) => ({ week: f.week, date: dateOf(f.week), value: f.value, lower: f.lower, upper: f.upper, predicted: true }))
    .sort((a, b) => a.date.getTime() - b.date.getTime())
  const points = [...observed, ...predicted].sort((a, b) => a.date.getTime() - b.date.getTime())
  if (points.length === 0) return <p className="muted">Aucune donnée pour cette région.</p>

  // La prévision part de la semaine depuis laquelle elle a été faite, si elle est affichée.
  const origin = observed.find((p) => p.week === forecasts[0]?.originWeek)
  const ahead = origin ? [origin, ...predicted] : predicted

  const x = scaleUtc()
    .domain([points[0].date, points[points.length - 1].date])
    .range([LEFT + 10, RIGHT - 24])
  const y = scaleLinear()
    .domain([0, max(points, (p) => p.upper) || 1])
    .range([BOTTOM, TOP])
    .nice(5)
  const path = line<Point>().x((p) => x(p.date)).y((p) => y(p.value))
  const band = area<Point>().x((p) => x(p.date)).y0((p) => y(p.lower)).y1((p) => y(p.upper))

  const step = Math.ceil((LABEL_WIDTH * points.length) / (RIGHT - LEFT))
  const current = active === null ? undefined : points[active]

  function handlePointer(event: PointerEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect()
    const position = ((event.clientX - box.left) / box.width) * WIDTH
    let nearest = 0
    points.forEach((p, i) => {
      if (Math.abs(x(p.date) - position) < Math.abs(x(points[nearest].date) - position)) nearest = i
    })
    setActive(nearest)
  }

  function handleKey(event: KeyboardEvent<SVGSVGElement>) {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return
    event.preventDefault()
    const move = event.key === 'ArrowLeft' ? -1 : 1
    setActive((i) => Math.min(points.length - 1, Math.max(0, (i ?? points.length - 1) + move)))
  }

  return (
    <figure className="forecast-chart">
      <figcaption>
        Passages aux urgences pour grippe · {region}
        <span className="muted">Taux pour 100 000 passages, tous âges, par semaine</span>
      </figcaption>
      <div className="forecast-scroll" ref={showLatestWeeks}>
        <div className="forecast-plot">
          <svg
            viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
            role="img"
            tabIndex={0}
            aria-label={`Courbe de ${region} : ${observed.length} semaines observées, puis ${predicted.length} semaines prévues. Les valeurs sont dans le tableau sous le graphique.`}
            onPointerMove={handlePointer}
            onPointerLeave={() => setActive(null)}
            onKeyDown={handleKey}
            onBlur={() => setActive(null)}
          >
            <g className="forecast-axis">
              {y.ticks(5).map((t) => (
                <g key={t} transform={`translate(0,${y(t)})`}>
                  <line x1={LEFT} x2={RIGHT} />
                  <text x={LEFT - 10} dy="0.35em" textAnchor="end">{formatRate(t)}</text>
                </g>
              ))}
              {points.map((p, i) => (points.length - 1 - i) % step === 0 && (
                <text key={p.week} x={x(p.date)} y={BOTTOM + 26} textAnchor="middle">{shortWeek(p.week)}</text>
              ))}
            </g>
            {current && (
              <line className="forecast-crosshair" x1={x(current.date)} x2={x(current.date)} y1={TOP} y2={BOTTOM} />
            )}
            <path className="forecast-band" d={band(ahead) ?? undefined} />
            <path className="forecast-observed" d={path(observed) ?? undefined} />
            <path className="forecast-predicted" d={path(ahead) ?? undefined} />
            {predicted.map((p) => (
              <circle key={p.week} className="forecast-dot" cx={x(p.date)} cy={y(p.value)} r="5" />
            ))}
            {current && !current.predicted && (
              <circle className="forecast-dot-observed" cx={x(current.date)} cy={y(current.value)} r="5" />
            )}
          </svg>
          {current && (
            <div
              className="forecast-tooltip"
              role="status"
              style={{
                left: `${(x(current.date) / WIDTH) * 100}%`,
                top: `${(y(current.upper) / HEIGHT) * 100}%`,
                transform: `translate(${x(current.date) > WIDTH / 2 ? 'calc(-100% - 12px)' : '12px'}, -25%)`,
              }}
            >
              <span>Semaine {shortWeek(current.week)} · {current.predicted ? 'prévu' : 'observé'}</span>
              <strong>{formatRate(current.value)}</strong>
              {current.predicted && (
                <span>entre {formatRate(current.lower)} et {formatRate(current.upper)}</span>
              )}
            </div>
          )}
        </div>
      </div>
      <ul className="forecast-legend">
        <li><i className="forecast-key" />Observé</li>
        <li><i className="forecast-key forecast-key-predicted" />Prévu</li>
        <li><i className="forecast-key forecast-key-band" />Intervalle à 80 %</li>
      </ul>
    </figure>
  )
}
