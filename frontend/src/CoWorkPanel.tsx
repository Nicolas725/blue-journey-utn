import { useState, type FormEvent } from 'react'

import type { SelectedAlbum } from './SelectAlbum'

export const MAX_SELECTED = 5

/** El pedido del botón «Agregar a mi biblioteca»: el router elige la skill por este texto, como con cualquier otro. */
const ADD_INTENT = 'agregá los discos seleccionados a mi biblioteca'

const SUGGESTION = 'Recomendame discos parecidos'

export type Notice = { kind: 'info' | 'error'; text: string }

type Props = {
  selected: SelectedAlbum[]
  onUnselect: (album: SelectedAlbum) => void
  /** Cuántos de los seleccionados se pueden agregar. Con 0, el botón no aparece. */
  addable: number
  /** El pedido que el agente está resolviendo, si hay uno. */
  working: string | null
  notice: Notice | null
  onAsk: (humanIntent: string, maxRecommendations: number) => void
}

/** El lugar desde donde el Oyente le pide algo al agente. No mira si está encendido: eso lo dice la respuesta. */
export function CoWorkPanel({ selected, onUnselect, addable, working, notice, onAsk }: Props) {
  const [humanIntent, setHumanIntent] = useState('')
  const [maxRecommendations, setMaxRecommendations] = useState(3)

  function submit(event: FormEvent) {
    event.preventDefault()
    onAsk(humanIntent, maxRecommendations)
  }

  return (
    <aside
      aria-labelledby="cowork-title"
      className="rounded-xl bg-white p-4 shadow-sm md:sticky md:top-5 md:max-h-[calc(100vh-2.5rem)] md:overflow-y-auto"
    >
      <h2 id="cowork-title" className="text-lg font-bold">
        Co-Work
      </h2>

      <h3 id="selection-title" className="mt-3 text-sm font-semibold">
        Selección ({selected.length}/{MAX_SELECTED})
      </h3>
      {selected.length === 0 ? (
        <p className="mt-1 text-sm text-muted">Tildá hasta {MAX_SELECTED} álbumes para pedirle algo al agente.</p>
      ) : (
        <ul aria-labelledby="selection-title" className="mt-1.5 flex flex-wrap gap-1.5">
          {selected.map((album) => (
            <li key={album.id} className="inline-flex items-center gap-1 rounded-full bg-paper py-0.5 pr-1 pl-2.5 text-sm">
              <span>{album.title}</span>
              <button
                type="button"
                aria-label={`Quitar ${album.title} de la selección`}
                className="grid size-5 cursor-pointer place-items-center rounded-full hover:bg-black/10"
                onClick={() => onUnselect(album)}
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      )}

      {addable > 0 && (
        <button
          type="button"
          disabled={working !== null}
          className="mt-4 w-full cursor-pointer rounded-md bg-accent px-3 py-2 text-sm font-semibold text-white disabled:cursor-wait disabled:opacity-60"
          onClick={() => onAsk(ADD_INTENT, maxRecommendations)}
        >
          {working === ADD_INTENT ? 'El agente prepara la Propuesta…' : `Agregar a mi biblioteca (${addable})`}
        </button>
      )}

      <form className="mt-4 grid gap-2" onSubmit={submit}>
        <label htmlFor="human-intent" className="text-sm font-semibold">
          Pedile algo al agente
        </label>
        <textarea
          id="human-intent"
          rows={3}
          maxLength={500}
          placeholder="Ej.: recomendame discos parecidos"
          className="w-full resize-y rounded-md border border-muted/50 px-2.5 py-1.5 text-sm"
          value={humanIntent}
          onChange={(event) => setHumanIntent(event.target.value)}
        />
        <button
          type="button"
          className="cursor-pointer justify-self-start rounded-full border border-current px-2.5 py-0.5 text-xs font-semibold text-accent"
          onClick={() => setHumanIntent(SUGGESTION)}
        >
          {SUGGESTION}
        </button>
        <label className="flex items-center gap-2 text-sm">
          Máximo de recomendaciones
          <select
            className="rounded-md border border-muted/50 bg-white px-2 py-0.5"
            value={maxRecommendations}
            onChange={(event) => setMaxRecommendations(Number(event.target.value))}
          >
            {[1, 2, 3, 4, 5].map((max) => (
              <option key={max}>{max}</option>
            ))}
          </select>
        </label>
        <button
          type="submit"
          disabled={working !== null}
          className="cursor-pointer rounded-md bg-accent px-3 py-2 text-sm font-semibold text-white disabled:cursor-wait disabled:opacity-60"
        >
          {working !== null && working !== ADD_INTENT ? 'El agente está trabajando…' : 'Pedir al agente'}
        </button>
      </form>

      {notice && (
        <p
          role={notice.kind === 'error' ? 'alert' : 'status'}
          className={`mt-3 rounded-lg px-3 py-2 text-sm ${
            notice.kind === 'error' ? 'bg-[#fde5e5] text-[#7c1414]' : 'bg-[#e8eefc] text-navy'
          }`}
        >
          {notice.text}
        </p>
      )}
    </aside>
  )
}
