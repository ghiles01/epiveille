import { useRef, useState } from 'react'
import type { ExplorationFilters, ProfileResult } from '../../api/types'
import { buildFilters, newRule, type Rule } from './filters'

interface Props {
  original: ProfileResult
  applied: ExplorationFilters
  onApply: (filters: ExplorationFilters) => void
}

export function FilterPanel({ original, applied, onApply }: Props) {
  const { columns } = original.profile
  const nextId = useRef(0)
  const [rules, setRules] = useState<Rule[]>([])
  const [dirty, setDirty] = useState(false)
  const [error, setError] = useState('')
  function edit(next: Rule[]) {
    setRules(next)
    setDirty(next.length > 0 || applied.length > 0)
    setError('')
  }

  return (
    <form className="card exploration-filters" onSubmit={event => {
      event.preventDefault()
      try {
        onApply(buildFilters(rules))
        setDirty(false)
        setError('')
      } catch (reason) {
        setError(reason instanceof Error ? reason.message : 'Vérifiez les filtres.')
      }
    }}>
      <div className="workshop-heading">
        <h2>Filtres d’exploration {applied.length > 0 && <span className="badge">{applied.length} en cours</span>}</h2>
        <button type="button" className="button" disabled={!columns.length} onClick={() =>
          edit([...rules, newRule(nextId.current++, columns[0])])}>Ajouter un filtre</button>
      </div>
      {(rules.length > 0 || applied.length > 0) && <>
        <p className="muted">Les lignes doivent satisfaire tous les filtres. Le prétraitement conserve le jeu complet.</p>
        {rules.map((rule, index) => {
          const update = (patch: Partial<Rule>) => edit(rules.map(item => item.id === rule.id ? { ...item, ...patch } : item))
          const stats = original.statistics[rule.column]
          const choices = stats && 'frequencies' in stats ? stats.frequencies.map(item => item.value) : []
          return (
            <fieldset className="params" key={rule.id}>
              <legend>Filtre {index + 1}</legend>
              <div className="form-grid">
                <label className="field">Colonne
                  <select value={rule.column} onChange={event => update(newRule(rule.id, columns[event.target.selectedIndex]))}>
                    {columns.map(column => <option key={column.name} value={column.name}>{column.name}</option>)}
                  </select>
                </label>
                <RuleFields rule={rule} choices={choices} update={update} />
              </div>
              <button type="button" className="filter-secondary" onClick={() =>
                edit(rules.filter(item => item.id !== rule.id))}>Retirer le filtre {index + 1}</button>
            </fieldset>
          )
        })}
        {error && <p className="api-error" role="alert">{error}</p>}
        <div className="filter-actions">
          <button className="button" type="submit">Appliquer les filtres</button>
          <button type="button" className="filter-secondary" onClick={() => {
            edit([])
            setDirty(false)
            onApply([])
          }}>Réinitialiser</button>
          {dirty && <span className="muted" role="status">Modifications non appliquées</span>}
        </div>
      </>}
    </form>
  )
}

function RuleFields({ rule, choices, update }: {
  rule: Rule
  choices: string[]
  update: (patch: Partial<Rule>) => void
}) {
  const { operator, type, value, values } = rule
  if (operator === 'between') {
    return (['min', 'max'] as const).map(key => (
      <label className="field" key={key}>
        {type === 'date' ? (key === 'min' ? 'Du' : 'Au') : (key === 'min' ? 'Minimum inclus' : 'Maximum inclus')}
        <input type={type === 'date' ? 'date' : 'number'} step={type === 'date' ? 1 : 'any'}
          value={rule[key]} onChange={event => update({ [key]: event.target.value })} />
      </label>
    ))
  }
  if (type === 'boolean') return (
    <label className="field">Est égal à
      <select value={value} onChange={event => update({ value: event.target.value })}>
        <option value="">Choisir une valeur</option>
        <option value="true">Oui</option>
        <option value="false">Non</option>
      </select>
    </label>
  )
  return (
    <>
      <label className="field">Condition
        <select value={operator} onChange={event =>
          update({ operator: event.target.value as Rule['operator'], value: '', values: [] })}>
          <option value="equals">Est égal à</option>
          <option value="in">Parmi les valeurs</option>
          <option value="contains">Contient</option>
        </select>
      </label>
      {operator === 'in' && choices.length > 0 ? (
        <div className="filter-options" role="group" aria-label="Valeurs acceptées">
          {choices.map(choice => (
            <label key={choice} className="field field-checkbox">
              <input type="checkbox" checked={values.includes(choice)} onChange={event =>
                update({ values: event.target.checked ? [...values, choice] : values.filter(item => item !== choice) })} />
              {choice}
            </label>
          ))}
        </div>
      ) : operator === 'in' ? (
        <label className="field">Une valeur par ligne
          <textarea rows={3} value={value} onChange={event => update({ value: event.target.value })} />
        </label>
      ) : (
        <label className="field">Valeur
          {operator === 'equals' && choices.length > 0 ? (
            <select value={value} onChange={event => update({ value: event.target.value })}>
              <option value="">Choisir une valeur</option>
              {choices.map(choice => <option key={choice} value={choice}>{choice}</option>)}
            </select>
          ) : <input value={value} onChange={event => update({ value: event.target.value })} />}
        </label>
      )}
    </>
  )
}
