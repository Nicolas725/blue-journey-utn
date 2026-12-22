import { applyPatch, unescapePathComponent, type Operation } from 'fast-json-patch'

import type { Library } from './api'

/**
 * Aplica un `json_patch` de la API. Sus `path` parten del documento de `GET /api/library`, que es `{ library }`.
 * No lo valida: el cambio ya está hecho, aunque la Biblioteca en memoria haya quedado vieja.
 */
export function patchLibrary(library: Library, jsonPatch: Operation[]): Library {
  const [validate, mutateDocument] = [false, false]
  return applyPatch({ library }, jsonPatch, validate, mutateDocument).newDocument.library
}

/** Los álbumes que el patch agrega: los de `/library/{album_id}` en sus operaciones `add`. */
export function addedAlbumIds(jsonPatch: Operation[]): string[] {
  return jsonPatch
    .filter(({ op }) => op === 'add')
    .map(({ path }) => unescapePathComponent(path.replace('/library/', '')))
}
