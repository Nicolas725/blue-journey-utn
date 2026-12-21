type Props = {
  /** `null` mientras no se sabe. */
  enabled: boolean | null
}

/** Dice si el agente puede trabajar. Es solo un indicador: no apaga nada ni deshabilita otros controles. */
export function AgentStatus({ enabled }: Props) {
  return (
    <div role="status" className="text-xs font-semibold whitespace-nowrap">
      {enabled !== null && (
        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 before:size-2 before:rounded-full before:bg-current ${
            enabled ? 'bg-[#e3f6ea] text-[#17663a]' : 'bg-[#fde5e5] text-[#a11b1b]'
          }`}
        >
          {enabled ? 'Agente encendido' : 'Agente apagado · solo lectura'}
        </span>
      )}
    </div>
  )
}
