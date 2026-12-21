/** Las vistas con pestaña propia, con los valores de `current_view`. La ficha se abre sobre cualquiera de ellas. */
export type View = 'catalog' | 'personal_library' | 'recommendations'

const TABS: [View, string][] = [
  ['catalog', 'Catálogo'],
  ['personal_library', 'Mi Biblioteca'],
  ['recommendations', 'Recomendaciones'],
]

type Props = { view: View; onSelect: (view: View) => void }

export function ViewTabs({ view, onSelect }: Props) {
  return (
    <nav aria-label="Vistas" className="flex flex-wrap gap-1">
      {TABS.map(([id, label]) => (
        <button
          key={id}
          type="button"
          aria-current={id === view ? 'page' : undefined}
          className="cursor-pointer rounded-md px-3 py-1.5 text-sm font-semibold hover:bg-white/10 aria-[current=page]:bg-white aria-[current=page]:text-navy"
          onClick={() => onSelect(id)}
        >
          {label}
        </button>
      ))}
    </nav>
  )
}
