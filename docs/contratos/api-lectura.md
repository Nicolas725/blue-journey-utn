# Contratos — API de lectura y endpoints

> [← Índice de contratos](../contratos.md)

## 3. Endpoints

| Método y ruta | Header | Con el MCP apagado |
|---|---|---|
| `GET /api/listeners` | no | funciona |
| `GET /api/library` | `X-Listener-Id` | funciona |
| `GET /api/albums`, `GET /api/albums/{album_id}` | `X-Listener-Id` | funciona |
| `GET /api/agent-status` | no | funciona (responde `mcp_enabled: false`) |
| `POST /cowork/intent` | `X-Listener-Id` | `503 mcp_disabled` |
| `POST /cowork/approve` | `X-Listener-Id` | `503 mcp_disabled` |

No hay `GET /cowork/state`. El estado compartido es la selección que llega con cada pedido (`selected_ids`, [§4](cowork-y-llm.md#4-post-coworkintent)) más la Biblioteca personal (`GET /api/library`).

`api` y `mcp` exponen además `GET /health`, fuera de `/api/*`. Responde `200` con `{"status": "ok"}` cuando el proceso está listo. Con `MCP_ENABLED=false`, el de `mcp` responde `503` con `{"status": "disabled"}`. Es operativo (Docker Compose y los scripts de prueba); la webapp no lo usa.

Las tres lecturas nuevas (`albums`, `albums/{album_id}` y `agent-status`) las define [Definir cómo se ve la webapp](https://github.com/Nicolas725/blue-journey-utn/issues/13). Son de solo lectura: no pasan por el agente ni modifican nada, así que no son Botones ciegos.

### `GET /api/listeners`

```json
{ "listeners": [ { "id": "ariel", "display_name": "Ariel" }, { "id": "juan-manuel", "display_name": "Juan Manuel" } ] }
```

### `GET /api/library`: el documento sobre el que se calcula el JSON Patch

Es un mapa indexado por `album_id`, para que los `path` del patch sean estables. Con una lista, los índices se corren al agregar o quitar.

```json
{
  "library": {
    "kind-of-blue-1959": { "title": "Kind of Blue", "artist": "Miles Davis", "added_at": "2026-12-20T10:00:00Z", "proposal_id": null },
    "folk-singer-1964":  { "title": "Folk Singer", "artist": "Muddy Waters", "added_at": "2026-12-20T10:00:00Z", "proposal_id": null }
  }
}
```

- `artist` sale de los `album_musicians` con `role = 'leader'`, unidos con " & ".
- `proposal_id` es `null` solo para los discos que precarga el seed.
- El orden es el de alta. Los que se agregaron juntos van por `album_id`, como en su JSON Patch: aplicar el patch de `COMMITTED` al documento anterior da el posterior, también en el orden.

### `GET /api/albums`: el Catálogo semilla para las vistas

Devuelve los 20 álbumes en una lista, ordenada por `family` (`jazz`, `bridge`, `blues`), después por `year` y, en el mismo año, por `title`. `in_personal_library` depende del Oyente del header.

```json
{
  "albums": [
    { "id": "kind-of-blue-1959", "title": "Kind of Blue", "artist": "Miles Davis", "year": 1959, "label": "Columbia",
      "family": "jazz", "styles": ["Jazz modal"], "in_personal_library": true }
  ]
}
```

- `artist` se arma igual que en `GET /api/library`.
- `family` es la `family` del estilo con `is_main = true`.
- `styles` son los `name` de `album_styles`, con el principal primero.
- No se expone `cover_url`. La webapp dibuja la tapa: un degradé según `family`, con las iniciales del título. Así no hay llamadas externas en tiempo de ejecución ni tapas con derechos de autor en el repo.

### `GET /api/albums/{album_id}`: la ficha

Tiene los mismos campos que un elemento de la lista, más el resumen y los músicos. Si el álbum no existe: `404 unknown_album`.

```json
{
  "id": "kind-of-blue-1959", "title": "Kind of Blue", "artist": "Miles Davis", "year": 1959, "label": "Columbia",
  "family": "jazz", "styles": ["Jazz modal"], "in_personal_library": true,
  "summary": "Sesiones de 1959 que llevaron el jazz modal al gran público.",
  "musicians": [ { "name": "Miles Davis", "role": "leader", "instrument": "trompeta" },
                 { "name": "John Coltrane", "role": "sideman", "instrument": "saxo tenor" } ],
  "source_url": "https://musicbrainz.org/release-group/…"
}
```

`musicians` va ordenado por `role` (`leader`, `sideman`, `producer`) y, dentro de cada rol, por `name`. Quien cumple dos roles aparece una vez por cada uno.

`summary` es `albums.documentary_summary`. Los valores que lee el Oyente (`styles`, `summary`, `instrument`) van en español, como sale del seed. Los que son identificadores (`family`, `role`) van en inglés.

### `GET /api/agent-status`: el indicador del agente

```json
{ "mcp_enabled": true }
```

- FastAPI consulta el `/health` del MCP con un timeout de 1 s, con el mismo chequeo que hace antes de `/cowork/*`. Si no responde `200`, `mcp_enabled` es `false`.
- La webapp lo pide al cargar, cada 10 s y después de cada `503 mcp_disabled`. Con esa respuesta muestra "Agente encendido" o "Agente apagado · solo lectura". Si la API no contesta, también muestra "Agente apagado · solo lectura".
- Es solo un indicador. Los botones de la webapp **no** se deshabilitan con el MCP apagado: se pueden tocar, `/cowork/*` responde `503 mcp_disabled` y la webapp muestra el mensaje. Así la Prueba 1 también se ve en pantalla.
