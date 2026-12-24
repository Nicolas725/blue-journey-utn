import { AlbumCover } from './AlbumCover'
import type { Album, Evidence, Recommendation } from './api'
import { InLibraryBadge } from './InLibraryBadge'
import { SelectAlbum, type SelectedAlbum, type Selection } from './SelectAlbum'

/** Las últimas Recomendaciones, junto con el pedido que las originó. */
export type LatestRecommendations = {
  humanIntent: string
  selected: SelectedAlbum[]
  recommendations: Recommendation[]
}

const CONNECTION: Record<Evidence['connection_type'], string> = {
  documentary_relation: 'Relación documentada',
  shared_musician: 'Mismo músico',
  // Los estilos los asignó el equipo: el enlace lleva al disco y no respalda el estilo.
  same_style: 'Mismo estilo (clasificación de Blue Journey)',
  same_label: 'Mismo sello',
  bridge_musician: 'Músico puente',
}

type Props = {
  /** `null` si el Oyente todavía no recibió ninguna. */
  latest: LatestRecommendations | null
  /** El Catálogo semilla: de ahí sale la `family` con la que se dibuja cada tapa. */
  albums: Album[]
  isInLibrary: (album: Album) => boolean
  selection: Selection
  onOpenAlbum: (albumId: string) => void
}

/** Qué se pidió y, abajo, cada disco recomendado con su explicación y su evidencia. */
export function RecommendationsView({ latest, albums, isInLibrary, selection, onOpenAlbum }: Props) {
  const albumOf = (albumId: string) => albums.find(({ id }) => id === albumId)

  return (
    <section>
      <h2 id="recommendations-title" className="text-lg font-bold">
        Recomendaciones
      </h2>
      {latest === null ? (
        <p className="mt-1 text-muted">
          Todavía no hay Recomendaciones. Tildá uno o más álbumes y pedíselas al agente en el panel de Co-Work.
        </p>
      ) : (
        <>
          <section aria-label="Tu pedido" className="mt-3 max-w-3xl rounded-xl bg-white p-3 shadow-sm">
            <p>
              Pediste: <q className="font-semibold">{latest.humanIntent}</q>
            </p>
            <ul aria-label="Álbumes del pedido" className="mt-2 flex flex-wrap gap-3">
              {latest.selected.map(({ id, title }) => (
                <li key={id} className="flex items-center gap-2 text-sm">
                  <Cover album={albumOf(id)} className="w-12" />
                  {title}
                </li>
              ))}
            </ul>
          </section>
          <ul aria-labelledby="recommendations-title" className="mt-4 grid max-w-3xl gap-3">
            {latest.recommendations.map((recommendation) => {
              const { album_id, title, artist, explanation, evidence } = recommendation
              const album = albumOf(album_id)
              const inLibrary = album !== undefined && isInLibrary(album)
              return (
                <li key={album_id} className="flex gap-4 rounded-xl bg-white p-3 shadow-sm">
                  <Cover album={album} className="w-24" />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        className="cursor-pointer text-left font-semibold hover:underline"
                        onClick={() => onOpenAlbum(album_id)}
                      >
                        {title}
                      </button>
                      {inLibrary && <InLibraryBadge />}
                    </div>
                    <p className="text-sm text-muted">{artist}</p>
                    <p className="mt-1.5">{explanation}</p>
                    <EvidenceList title={title} evidence={evidence} selected={latest.selected} />
                    <div className="mt-2">
                      <SelectAlbum album={{ id: album_id, title }} selection={selection} disabled={inLibrary} />
                    </div>
                  </div>
                </li>
              )
            })}
          </ul>
        </>
      )}
    </section>
  )
}

function Cover({ album, className }: { album: Album | undefined; className: string }) {
  return <div className={`shrink-0 ${className}`}>{album && <AlbumCover album={album} />}</div>
}

/** Cuántos caminos se ven sin desplegar. La API manda primero uno por cada álbum del pedido, que son hasta 5. */
const VISIBLE_EVIDENCE = 5

type EvidenceListProps = { title: string; evidence: Evidence[]; selected: SelectedAlbum[] }

function EvidenceList({ title, evidence, selected }: EvidenceListProps) {
  // Con un solo álbum en el pedido, todos los caminos salen de él y no hace falta decirlo.
  const connectsWith = ({ evidence_path: [selectedId] }: Evidence) =>
    selected.length > 1 ? selected.find(({ id }) => id === selectedId)?.title : undefined
  const visible = evidence.slice(0, VISIBLE_EVIDENCE)
  const folded = evidence.slice(VISIBLE_EVIDENCE)

  return (
    <div className="mt-2 border-l-2 border-paper pl-3 text-sm">
      <ul aria-label={`Evidencia de ${title}`} className="grid gap-1">
        {visible.map((path) => (
          <EvidenceItem key={path.evidence_path.join(' ')} path={path} connectsWith={connectsWith(path)} />
        ))}
      </ul>
      {folded.length > 0 && (
        <details className="mt-1">
          <summary className="cursor-pointer text-muted">Ver toda la evidencia ({folded.length} más)</summary>
          <ul aria-label={`Más evidencia de ${title}`} className="mt-1 grid gap-1">
            {folded.map((path) => (
              <EvidenceItem key={path.evidence_path.join(' ')} path={path} connectsWith={connectsWith(path)} />
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}

function EvidenceItem({ path, connectsWith }: { path: Evidence; connectsWith: string | undefined }) {
  return (
    <li>
      {connectsWith && <span className="text-muted">Con {connectsWith} · </span>}
      <span className="font-semibold">{CONNECTION[path.connection_type]}:</span> {path.detail}{' '}
      <a className="text-accent underline" href={path.source_url} target="_blank" rel="noreferrer">
        fuente
      </a>
    </li>
  )
}
