type Props = { message: string; onRetry: () => void }

/** Aviso de una lectura que falló, con la opción de repetirla. */
export function LoadError({ message, onRetry }: Props) {
  return (
    <div role="alert" className="max-w-xl rounded-lg bg-[#fde5e5] px-4 py-3 text-sm text-[#7c1414]">
      <p>{message}</p>
      <button
        type="button"
        className="mt-2 cursor-pointer rounded-md border border-current px-3 py-1 font-semibold"
        onClick={onRetry}
      >
        Reintentar
      </button>
    </div>
  )
}
