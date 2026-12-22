import { Dialog } from '@base-ui/react/dialog'

import type { Proposal } from './api'

type Props = {
  proposal: Proposal
  /** La decisión ya se mandó y todavía no volvió la respuesta. */
  deciding: boolean
  /** Por qué falló la última decisión. La Propuesta sigue pendiente. */
  error: string | null
  onDecide: (approved: boolean) => void
}

/**
 * Lo que el agente preparó, a la espera del Oyente. Solo se cierra con Aprobar o Cancelar: `open` queda fijo, así que
 * Esc o un clic afuera no hacen nada. No es `modal` para que el Selector de Oyente siga a mano, por encima del fondo.
 */
export function ProposalDialog({ proposal, deciding, error, onDecide }: Props) {
  return (
    <Dialog.Root open modal={false} disablePointerDismissal>
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 z-40 bg-black/60" />
        <Dialog.Popup className="fixed top-1/2 left-1/2 z-40 max-h-[calc(100vh-9rem)] w-[min(38rem,92vw)] -translate-1/2 overflow-y-auto rounded-xl border-t-4 border-accent bg-white p-6 shadow-2xl outline-none">
          <p className="text-xs font-semibold text-muted">Propuesta · espera tu decisión</p>
          <Dialog.Title className="mt-1 text-lg font-bold">{proposal.human_summary}</Dialog.Title>
          {/* Después de un error no siempre se sabe si el cambio llegó a guardarse: lo dice el aviso de abajo. */}
          {!error && (
            <Dialog.Description className="mt-1 text-sm text-muted">
              Todavía no cambió nada en tu Biblioteca personal.
            </Dialog.Description>
          )}

          <table className="mt-4 w-full text-left text-sm">
            <thead className="text-xs text-muted">
              <tr>
                <th className="pb-1 font-semibold">Álbum</th>
                <th className="pb-1 font-semibold">Ahora</th>
                <th className="pb-1 font-semibold">Si aprobás</th>
              </tr>
            </thead>
            <tbody>
              {proposal.diffs.map(({ id, album, current_value, proposed_value }) => (
                <tr key={id} className="border-t border-paper align-top">
                  <td className="py-2 pr-3">
                    <span className="block font-semibold">{album.title}</span>
                    <span className="text-muted">{album.artist}</span>
                  </td>
                  <td className="py-2 pr-3 text-muted">{inLibrary(current_value)}</td>
                  <td className="py-2 font-semibold">{inLibrary(proposed_value)}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <details className="mt-3 text-sm">
            <summary className="cursor-pointer text-muted">Detalle técnico · {proposal.proposal_id}</summary>
            <pre className="mt-2 overflow-x-auto rounded-md bg-paper p-3 text-xs">
              {JSON.stringify(proposal.json_patch, null, 2)}
            </pre>
          </details>

          {error && (
            <p role="alert" className="mt-4 rounded-lg bg-[#fde5e5] px-3 py-2 text-sm text-[#7c1414]">
              {error}
            </p>
          )}

          <div className="mt-5 flex justify-end gap-2">
            <button
              type="button"
              disabled={deciding}
              className="cursor-pointer rounded-md border border-current px-4 py-2 text-sm font-semibold text-accent disabled:cursor-wait disabled:opacity-60"
              onClick={() => onDecide(false)}
            >
              Cancelar
            </button>
            <button
              type="button"
              disabled={deciding}
              className="cursor-pointer rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white disabled:cursor-wait disabled:opacity-60"
              onClick={() => onDecide(true)}
            >
              Aprobar
            </button>
          </div>
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

const inLibrary = (value: boolean) => (value ? 'En tu biblioteca' : 'No está en tu biblioteca')
