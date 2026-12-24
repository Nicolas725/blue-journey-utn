import { useEffect, useRef, useState } from 'react'

/**
 * Una lectura de la API que se hace al montar el componente. `data` es `null` hasta que llega.
 * Si `load` depende de un Oyente o de un álbum, el componente se monta con ese id como `key`:
 * así la respuesta tardía de uno nunca pisa la de otro.
 */
export function useLoaded<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null)
  const [failed, setFailed] = useState(false)
  // Solo vale la última lectura que se pidió: una anterior que llega tarde se descarta.
  const lastLoad = useRef(0)
  const upToDate = useRef(false)

  function reload() {
    const thisLoad = ++lastLoad.current
    upToDate.current = false
    setFailed(false)
    load().then(
      (loaded) => {
        if (thisLoad !== lastLoad.current) return
        upToDate.current = true
        setData(loaded)
      },
      () => {
        if (thisLoad === lastLoad.current) setFailed(true)
      },
    )
  }

  /** Aplica en memoria un cambio que la API ya hizo. Si la lectura falta, falló o está en curso, se vuelve a pedir. */
  function update(change: (current: T) => T) {
    if (upToDate.current) setData((current) => change(current as T))
    else reload()
  }

  // biome-ignore lint/correctness/useExhaustiveDependencies: la lectura se dispara solo al montar; cada id usa su propia key.
  useEffect(reload, [])

  return { data, failed, reload, update }
}
