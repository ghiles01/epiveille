import type { AlgorithmParam } from '../../api/types'
import type { ParamsDraft } from './params'

/**
 * Formulaire des réglages d'un algorithme, construit à partir de sa description dans le
 * registre de ml-service. Ajouter un réglage en Python suffit : il apparaît ici tout seul.
 * Valeurs de départ : initialDraft ; conversion avant l'envoi : toParamValues (params.ts).
 */

interface DynamicParamsFormProps {
  params: AlgorithmParam[]
  draft: ParamsDraft
  onChange: (draft: ParamsDraft) => void
  disabled?: boolean
}

export function DynamicParamsForm({ params, draft, onChange, disabled = false }: DynamicParamsFormProps) {
  if (params.length === 0) return <p className="muted">Cet algorithme n’a pas de réglage.</p>

  function update(name: string, value: string | boolean) {
    onChange({ ...draft, [name]: value })
  }

  return (
    <div className="form-grid">
      {params.map((param) => {
        const id = `param-${param.name}`
        const hint = param.help || rangeHint(param)
        if (param.type === 'bool') {
          return (
            <label key={param.name} className="field field-checkbox" htmlFor={id}>
              <input
                id={id}
                type="checkbox"
                checked={draft[param.name] === true}
                disabled={disabled}
                onChange={(e) => update(param.name, e.target.checked)}
              />
              {param.label}
            </label>
          )
        }
        const value = String(draft[param.name] ?? '')
        return (
          <div key={param.name} className="field">
            <label htmlFor={id}>{param.label}</label>
            {param.type === 'choice' ? (
              <select id={id} value={value} disabled={disabled} onChange={(e) => update(param.name, e.target.value)}>
                {param.choices.map((choice) => (
                  <option key={choice} value={choice}>
                    {choice}
                  </option>
                ))}
              </select>
            ) : (
              <input
                id={id}
                type={param.type === 'str' ? 'text' : 'number'}
                inputMode={param.type === 'float' ? 'decimal' : undefined}
                step={param.type === 'int' ? 1 : 'any'}
                min={param.min ?? undefined}
                max={param.max ?? undefined}
                value={value}
                disabled={disabled}
                aria-describedby={hint ? `${id}-hint` : undefined}
                onChange={(e) => update(param.name, e.target.value)}
              />
            )}
            {hint && (
              <small id={`${id}-hint`} className="muted">
                {hint}
              </small>
            )}
          </div>
        )
      })}
    </div>
  )
}

function rangeHint(param: AlgorithmParam): string {
  if (param.min !== null && param.max !== null) return `Entre ${param.min} et ${param.max}`
  if (param.min !== null) return `Au moins ${param.min}`
  if (param.max !== null) return `Au plus ${param.max}`
  return ''
}
