# 09 · Ajouter une page

Les pages sont dans `frontend/src/features/`, une par dossier. Toutes celles du menu existent déjà,
souvent avec des données fictives : avant d'en créer une, regardez si la vôtre est là.

Exemple complet : `features/training/TrainingPage.tsx` (formulaire, appel `POST`, résultats).

## 1. Créer le fichier

`frontend/src/features/seasons/SeasonsPage.tsx` :

```tsx
import { ApiStatus } from '../../components/ApiStatus'
import { DataTable } from '../../components/DataTable'
import { PagePlaceholder } from '../../components/layout/PagePlaceholder'
import { useApi } from '../../hooks/useApi'

interface SimilarSeason {
  season: string
  distance: number
}

export function SeasonsPage() {
  const { data, error, loading } = useApi<SimilarSeason[]>('/similar-seasons?region=84')

  return (
    <PagePlaceholder
      title="Saisons semblables"
      description="Les saisons passées qui ressemblent le plus à la saison en cours."
      lot="lot 4"
    >
      <ApiStatus loading={loading} error={error} />
      {data && (
        <DataTable
          rows={data}
          rowKey={(s) => s.season}
          columns={[
            { header: 'Saison', render: (s) => s.season },
            { header: 'Distance', render: (s) => s.distance.toFixed(2) },
          ]}
        />
      )}
    </PagePlaceholder>
  )
}
```

- `useApi('/…')` appelle le backend (`/api/…`) avec le jeton de l'utilisateur, et donne `data`,
  `error` et `loading`. L'adresse s'écrit sans `/api`.
- `ApiStatus` affiche « Chargement… » ou l'erreur. Une erreur 501 affiche le message du backend
  (« pas encore implémenté (lot 4) »).
- `PagePlaceholder` donne le titre, la description et l'encadré « Pour l'équipe : ce qui reste à
  faire » (paramètres `endpoints` et `files`). Quand la page est finie, on peut le remplacer par un
  simple `<section className="page">`.

## 2. L'ajouter au menu et aux routes

Dans `src/components/layout/Layout.tsx`, une ligne dans la bonne section de `SECTIONS` :

```tsx
{ to: '/seasons', label: 'Saisons semblables' },
```

Pour la réserver à certains rôles : `{ to: '/seasons', label: '…', roles: ['EXPERT', 'ADMIN'] }`.
Cacher un lien ne protège rien : c'est le backend qui refuse l'accès (`@PreAuthorize`).

Dans `src/App.tsx`, l'import et la route :

```tsx
import { SeasonsPage } from './features/seasons/SeasonsPage'
// …
<Route path="seasons" element={<SeasonsPage />} />
```

## 3. Envoyer des données (POST)

`useApi` est fait pour lire. Pour envoyer, on appelle `api` dans une fonction, comme dans
`TrainingPage.tsx` :

```tsx
import { api } from '../../api/client'
import { describeError } from '../../hooks/useApi'

async function handleSubmit() {
  setError(null)
  try {
    setResult(await api<Result>('/alerts/1/decision', {
      method: 'POST',
      body: JSON.stringify({ decision: 'VALIDATED' }),
    }))
  } catch (e) {
    setError(describeError(e))
  }
}
```

## 4. Les types

- Données calculées par ml-service : le type est généré. On l'importe depuis `src/api/types.ts`,
  en ajoutant un alias si besoin (guide 07, partie C).
- Données propres au backend (alertes, comptes) : on écrit l'`interface` dans la page, ou dans
  `src/api/types.ts` si plusieurs pages s'en servent. Les noms des champs sont ceux du JSON (camelCase).

## 5. La mise en forme

Les styles communs sont dans `src/App.css`. Classes utiles :

| Classe | Pour |
|---|---|
| `card` | Un bloc blanc avec une ombre |
| `card-grid` | Des blocs côte à côte, qui passent les uns sous les autres sur mobile |
| `form-grid`, `field` | Un formulaire en colonnes, un champ avec son libellé |
| `metrics`, `metric` | Des chiffres clés en grand |
| `segmented` | Des boutons de choix (« Classification » / « Régression ») |
| `badge`, `badge-ok`, `badge-todo` | Une étiquette |
| `muted` | Un texte secondaire, en gris |
| `api-error`, `demo-notice` | Un message d'erreur, un bandeau « données fictives » |

Composants réutilisables : `DataTable` (tableau), `AlgorithmsTable` (algorithmes d'une famille),
`DynamicParamsForm` (réglages d'un algorithme, construits depuis le registre).

## 6. Vérifier

La page se met à jour seule pendant que vous écrivez. Avant la pull request :

```
docker compose exec frontend npm run lint
docker compose exec frontend npm run build
```

`build` vérifie aussi les types : une faute de nom de champ y apparaît.
