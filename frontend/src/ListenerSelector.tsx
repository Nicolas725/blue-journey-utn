import type { Listener } from './api'

type Props = {
  listeners: Listener[]
  selectedId: string | null
  onSelect: (listenerId: string) => void
}

/** Dice a nombre de quién se usa Blue Journey. No autentica ni modifica datos. */
export function ListenerSelector({ listeners, selectedId, onSelect }: Props) {
  return (
    <label className="flex items-center gap-2 text-sm">
      Oyente
      <select
        className="rounded-md bg-white px-2 py-1 text-ink"
        value={selectedId ?? ''}
        onChange={(event) => onSelect(event.target.value)}
      >
        <option value="" disabled>
          Elegí un Oyente
        </option>
        {listeners.map((listener) => (
          <option key={listener.id} value={listener.id}>
            {listener.display_name}
          </option>
        ))}
      </select>
    </label>
  )
}
