import { useEffect, useState } from 'react'

/**
 * Una lectura de la API que se hace al montar el componente. `data` es `null` hasta que llega.
 * Si `load` depende de un Oyente o de un álbum, el componente se monta con ese id como `key`:
 * así la respuesta tardía de uno nunca pisa la de otro.
 */
export function useLoaded<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null)
  const [failed, setFailed] = useState(false)

  function reload() {
    setFailed(false)
    load().then(
      (loaded) => setData(loaded),
      () => setFailed(true),
    )
  }

  useEffect(reload, [])

  return { data, failed, reload }
}
