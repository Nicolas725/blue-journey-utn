# Investigación: FastMCP en Python — Resources por id, Tools tipadas y pausa de aprobación

> **Nota (24/12/2026):** esta investigación es del 10/12/2026 y se conserva como se escribió. Algunas de sus recomendaciones no se siguieron. Lo vigente está en los [ADR](../adr/) y los [contratos](../contratos.md).

> Identificadores actualizados al inglés según [contratos (§1)](../contratos/modelo-y-oyentes.md#1-mapeo-dominio--código).

> Responde el punto **A** de la Hoja de Ruta (sección 5) y sirve de insumo para el punto **F** (arquitectura de procesos).
> Fecha de consulta: 10/12/2026. Fuentes primarias al final, con la versión consultada.

## 0. Versiones vigentes (lo primero que hay que saber)

| Paquete | Última versión | Publicada | Nota |
| :--- | :--- | :--- | :--- |
| `fastmcp` (PrefectHQ, ex jlowin) | **4.2.8** | 09/12/2026 | Requiere Python **>= 3.11**. La 4.x se apoya en el SDK oficial `mcp` v2. |
| `mcp` (SDK oficial) | **2.3.0** | 02/10/2026 | En v2 la clase `FastMCP` **se renombró a `MCPServer`**. |
| `langgraph` | **1.3.1** | 10/12/2026 | `interrupt()` y `Command` en `langgraph.types`. |
| `langgraph-checkpoint-postgres` | **3.2.1** | 14/11/2026 | Depende de `psycopg>=3.2` y `psycopg-pool>=3.2`. |
| `jsonpatch` | **1.48** | 19/11/2026 | RFC 6902. Requiere Python >= 3.11. |

**¿FastMCP 2.x, 4.x o el `FastMCP` del SDK oficial?**

- El SDK oficial `mcp` v2 ya no trae `FastMCP`: la guía de migración dice que importar `mcp.server.fastmcp` "raises `ModuleNotFoundError`". El reemplazo es `from mcp.server.mcpserver import MCPServer`. Todo tutorial con `from mcp.server.fastmcp import FastMCP` es del SDK v1 y está desactualizado.
- La consigna nombra **FastMCP**, así que usamos el paquete independiente `fastmcp` (`from fastmcp import FastMCP`), **versión 4.x**. La rama 2.x quedó congelada en 2.14.7 (abril 2026). No conviene arrancar un proyecto nuevo con ella.
- Pines sugeridos: `fastmcp>=4.2,<5`, `pydantic>=2.12` (FastMCP 4 lo exige), y `fastapi>=0.133` si FastAPI y FastMCP comparten entorno (FastMCP 4 pide Starlette >= 1.0.1).
- Cambio de protocolo: la spec MCP vigente es la **2026-07-28**, que es *stateless*, sin handshake `initialize`. FastMCP 4 sirve las dos "eras" y negocia la versión en cada conexión. Lo que nos importa:
  - `ctx.set_state` **no persiste entre llamadas** en la era moderna, así que el estado de la Propuesta no puede vivir en memoria del servidor MCP.
  - `ctx.elicit()` **falla** en conexiones 2026-07-28.
  - `client.ping()` también falla en la era moderna.

## 1. MCP Resources filtrados por id (resource templates)

Un *resource template* es un `@mcp.resource` con `{parametros}` en la URI que coinciden con los argumentos de la función. Para `bluejourney://album/{id}`:

```python
# mcp_server/server.py
from fastmcp import FastMCP
from fastmcp.exceptions import ResourceError

mcp = FastMCP("blue-journey")

@mcp.resource("bluejourney://album/{album_id}", mime_type="application/json")
async def album(album_id: str) -> dict:
    fila = await repo.get_album(album_id)          # SELECT de solo lectura
    if fila is None:
        raise ResourceError(f"Álbum {album_id} no existe")
    return fila                                     # dict -> JSON
```

Detalles verificados en la doc de FastMCP:

- `{param}` toma **un** segmento. `{param*}` toma varios segmentos, barras incluidas.
- `{?param}` es un query param opcional (desde 2.13.0) y la función tiene que darle valor por defecto. `{?param*}` es repetible y llega como **lista**.
- Si el handler devuelve `dict` o `list`, FastMCP lo serializa a JSON, pero el MIME queda `text/plain` salvo que pasemos `mime_type="application/json"`.
- Desde 4.0 hay *path security* activada por defecto: rechaza `..`, rutas absolutas y bytes nulos antes de llegar al handler. El error "resource not found" pasó a código `-32602`.

**Para filtrar por `selected_ids`** tenemos dos opciones:

1. **Una lectura por id.** El agente hace `read_resource("bluejourney://album/kind-of-blue-1959")` por cada id. Es lo más simple y cada lectura queda trazable.
2. **Un template de lote** con query repetible:

   ```python
   @mcp.resource("bluejourney://albums{?ids*}", mime_type="application/json")
   async def albums(ids: list[str] | None = None) -> list[dict]:
       return await repo.get_albums(ids or [])     # WHERE id = ANY(%s)
   ```

   Se consulta con `bluejourney://albums?ids=kind-of-blue-1959&ids=folk-singer-1964`.

Hay que respetar `constraints.max_registros_lote` en los dos casos. Para la Biblioteca personal se usa el mismo patrón: `bluejourney://library/{listener_id}`.

Del lado cliente (el agente):

```python
contenido = await client.read_resource("bluejourney://album/kind-of-blue-1959")
datos = json.loads(contenido[0].text)
```

## 2. Tools tipadas con Pydantic

FastMCP arma el `inputSchema` a partir de las anotaciones de tipo: soporta `BaseModel`, `Annotated` y `Field` con `ge`/`le`, `min_length`, `pattern`, etc. Si la Tool devuelve un modelo Pydantic o un `dict`, la respuesta sale siempre como *structured content*, con `outputSchema` generado a partir del tipo de retorno. Dos cuidados:

- Un parámetro que es un `BaseModel` se manda como **objeto JSON**, no como string.
- `strict_input_validation=True` (desde 2.13.0) impide que `"10"` se convierta solo en `10`.

```python
from typing import Annotated, Literal
from pydantic import BaseModel, Field
from fastmcp.exceptions import ToolError

class CambioCampo(BaseModel):
    id: str
    field: str
    current_value: object | None
    proposed_value: object

class PropuestaOut(BaseModel):
    proposal_id: str = Field(pattern=r"^HITL-[0-9A-F]{8}$")
    status: Literal["AWAITING_HUMAN_APPROVAL"]
    diffs: list[CambioCampo]
    json_patch: list[dict]          # el mismo patch que se aplicará si se aprueba

@mcp.tool(annotations={"readOnlyHint": False}, tags={"hitl"})
async def propose_add_to_library(
    proposal_id: str,
    listener_id: str,
    selected_ids: Annotated[list[str], Field(min_length=1, max_length=5)],
) -> PropuestaOut:
    """Calcula el diff de agregar álbumes a la Biblioteca. NO modifica la Biblioteca."""
    ...

class ConfirmacionOut(BaseModel):
    status: Literal["COMMITTED"]
    json_patch: list[dict]

@mcp.tool(annotations={"destructiveHint": False, "idempotentHint": True}, tags={"hitl"})
async def confirm_add_to_library(proposal_id: str, reviewed_by: str) -> ConfirmacionOut:
    """Aplica una Propuesta APROBADA. Falla si no está en estado APPROVED."""
    ...
```

- Para errores de negocio (id inexistente, Propuesta no aprobada) se usa `raise ToolError("...")`. En el protocolo vuelve como resultado con `isError: true`.
- En el cliente, `call_tool()` **lanza `ToolError`** por defecto. Con `raise_on_error=False` el error se revisa en `result.is_error`.
- `result.data` trae el objeto ya hidratado y `result.structured_content` el JSON crudo.
- Las `annotations` (`readOnlyHint`, `destructiveHint`) son solo informativas: **no protegen nada**. La protección real es el estado de la Propuesta.

## 3. Transporte y procesos: ¿MCP aparte o montado en FastAPI?

| Transporte | Para qué sirve según la doc de FastMCP |
| :--- | :--- |
| stdio (default) | Local o CLI. El cliente lanza un proceso por sesión. |
| **HTTP (Streamable)** | "Recommended choice for network-based deployments". Endpoint por defecto `/mcp`. |
| SSE | Legado. "Recommend using HTTP transport instead of SSE for all new projects". |

**Opción A — proceso aparte (recomendada):**

```python
# mcp_server/server.py
if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8001)   # http://127.0.0.1:8001/mcp
```

También se puede levantar con `fastmcp run mcp_server/server.py --transport http --port 8001`. El agente, dentro de FastAPI, se conecta como cliente:

```python
from fastmcp import Client
async with Client("http://127.0.0.1:8001/mcp", timeout=10.0) as client:
    r = await client.call_tool("propose_add_to_library", {...})
```

**Opción B — montado en FastAPI:** `mcp_app = mcp.http_app(path="/")`, después `app = FastAPI(lifespan=mcp_app.lifespan)` y `app.mount("/mcp", mcp_app)`. Pasarle el lifespan es obligatorio; si ya hay uno, se combinan con `combine_lifespans`. Esta opción funciona, pero para nosotros tiene dos contras:

- "Apagar FastMCP" no se puede demostrar sin apagar todo el backend.
- Es más fácil que alguien escriba en la BD desde FastAPI "por atajo" y se cuele un botón ciego.

**Tests:** `Client(mcp)` le pasa la instancia directamente, en memoria, sin red ni subproceso. Viene bien para tests unitarios de Tools y Resources.

## 4. Cómo garantizar el 503 con "MCP apagado"

Hay dos causas posibles y conviene cubrir las dos:

```python
# backend/cowork/deps.py
from fastapi import HTTPException
DETALLE = "Agente/MCP desactivado. Zero Blind Buttons impide mutar datos."

async def require_mcp() -> None:
    if not settings.MCP_ENABLED:                       # 1) flag
        raise HTTPException(503, DETALLE)
    try:                                               # 2) servidor caído
        async with httpx.AsyncClient(timeout=1.0) as h:
            (await h.get(f"{settings.MCP_BASE}/health")).raise_for_status()
    except Exception:
        raise HTTPException(503, DETALLE)

@router.post("/cowork/intent", dependencies=[Depends(require_mcp)])
async def intent(body: IntentRequest): ...
@router.post("/cowork/approve", dependencies=[Depends(require_mcp)])
async def approve(body: ApprovalRequest): ...
```

- `/health` en el servidor MCP se define con `@mcp.custom_route("/health", methods=["GET"])`. **No hay que usar `client.ping()`**: en la era 2026-07-28 falla con `Method not found`.
- **Orden:** la dependencia corre **antes** de llamar al LLM, crear la Propuesta o tocar la BD. Así el 503 deja la base intacta, incluida la tabla de Propuestas.
- **Carrera:** el MCP puede estar vivo en el chequeo y caerse a mitad del pedido. Por eso también hay que envolver las llamadas `call_tool` / `read_resource` en `try/except`, devolver 503 ante errores de conexión y no escribir nada antes de recibir la respuesta de la Tool.
- **Defensa en profundidad:** agregar en el servidor MCP un `Middleware` con `on_call_tool` que haga `raise ToolError(...)` si `MCP_ENABLED` es falso. El servidor queda cerrado aunque alguien lo llame directo.
- **Regla de arquitectura:** el backend FastAPI **no escribe** en las tablas de dominio (Biblioteca). Solo el proceso MCP lo hace. Si se quiere reforzar, el MCP usa un rol de PostgreSQL con permiso de escritura y FastAPI uno de solo lectura.

## 5. La pausa de aprobación (HITL en 2 fases)

### 5.1 Con LangGraph `interrupt()` + `Command(resume=...)`

Hechos verificados en la doc de LangGraph:

- `from langgraph.types import interrupt, Command`.
- Exige **checkpointer** al compilar y **`thread_id`** en `config={"configurable": {"thread_id": ...}}`. Si se reusa el mismo `thread_id`, se retoma el hilo.
- El payload de `interrupt()` tiene que ser JSON-serializable. Con `invoke`/`ainvoke` aparece en `result["__interrupt__"]`.
- Para retomar se llama otra vez al grafo con `Command(resume=valor)` y **el mismo `thread_id`**. Ese valor es lo que devuelve `interrupt()`.
- **Trampa:** al retomar, **el nodo se vuelve a ejecutar desde el principio**. Todo lo que esté antes de `interrupt()` se repite, así que tiene que ser idempotente. Lo mejor es un nodo dedicado que solo tenga el `interrupt()`.
- `InMemorySaver` pierde todo al reiniciar el proceso. Para Postgres está `langgraph-checkpoint-postgres`: `PostgresSaver` (sync) o `AsyncPostgresSaver` (`langgraph.checkpoint.postgres.aio`). Los dos se usan como *context manager* con `from_conn_string(DB_URI)`. La primera vez hay que llamar a `.setup()`, que crea las tablas. Si pasamos una conexión propia, tiene que tener `autocommit=True` y `row_factory=dict_row`. Funciona sobre nuestra misma PostgreSQL 16.

```python
# backend/agente/grafo.py
def propose(state):          # llama a la Tool MCP de propuesta (no muta la Biblioteca)
    return {"proposal": ...}

def human_gate(state):      # nodo SOLO con el interrupt
    decision = interrupt({"ui_component": "HITL_DIFF_CARD", "proposal": state["proposal"]})
    return Command(goto="confirm" if decision["approved"] else "cancel",
                   update={"reviewed_by": decision["reviewed_by"]})

# backend/main.py
@asynccontextmanager
async def lifespan(app):
    async with AsyncPostgresSaver.from_conn_string(DB_URI) as saver:
        await saver.setup()
        app.state.grafo = builder.compile(checkpointer=saver)
        yield

# POST /cowork/intent   -> thread_id = proposal_id = "HITL-XXXXXXXX"
out = await grafo.ainvoke(entrada, {"configurable": {"thread_id": pid}})
return out["__interrupt__"][0].value                      # tarjeta HITL_DIFF_CARD

# POST /cowork/approve
out = await grafo.ainvoke(Command(resume={"approved": b.approved, "reviewed_by": b.reviewed_by}),
                          {"configurable": {"thread_id": b.proposal_id}})
```

### 5.2 Sin LangGraph: Propuesta guardada en la BD (máquina de estados)

Una tabla `proposals(id, status, listener_id, selected_ids, skill, json_patch jsonb, reviewed_by, created_at, resolved_at)` con estos estados: `AWAITING_HUMAN_APPROVAL → APPROVED → COMMITTED`, o `AWAITING_HUMAN_APPROVAL → CANCELLED_BY_HUMAN`.

- **Fase 1:** la Tool `propose_*` lee, calcula el patch e inserta la fila en `AWAITING_HUMAN_APPROVAL`. Escribe solo en `proposals`, nunca en la Biblioteca.
- **Fase 2:** la transición se hace de forma atómica, así un doble click no aplica el cambio dos veces:

  ```sql
  UPDATE proposals SET status = 'APPROVED', reviewed_by = %s, resolved_at = now()
  WHERE id = %s AND status = 'AWAITING_HUMAN_APPROVAL' RETURNING id;
  ```

  Si no devuelve filas, la respuesta es 409. Con `approved=false` se pasa a `CANCELLED_BY_HUMAN` sin llamar a ninguna Tool. Con `approved=true` se llama a `confirm_*`, que aplica el patch y marca `COMMITTED` **en la misma transacción**.

### 5.3 Comparación

| Criterio | LangGraph `interrupt()` | Propuesta en BD |
| :--- | :--- | :--- |
| Coincide con la consigna ("interrupt()") | Sí, literal | No, hay que justificarlo |
| Dependencias extra | `langgraph`, `langgraph-checkpoint-postgres`, `psycopg[pool]` | Ninguna |
| Estado legible para auditoría | Checkpoints serializados (opacos) | Fila SQL legible, ideal para la Prueba 4 |
| Sobrevive reinicios | Sí, con `PostgresSaver` | Sí |
| Riesgos | Re-ejecución del nodo, `thread_id` mal propagado, lifespan del saver | Pocos; doble aprobación resuelta con el `UPDATE ... WHERE status` |

Las dos opciones necesitan la Tool de propuesta y la de confirmación en el MCP. LangGraph **solo orquesta la pausa**: no reemplaza a la tabla como fuente de verdad del estado.

**Descartado:** usar la pausa nativa de MCP (`ctx.elicit()`, o `InputRequiredResult` de FastMCP 4). La aprobación llega por `POST /cowork/approve` desde React, no desde el cliente MCP, y `elicit` no funciona en la era 2026-07-28.

## 6. JSON Patch (RFC 6902) en Python

`jsonpatch.make_patch(src, dst)` (equivalente a `JsonPatch.from_diff`) genera el patch y `patch.patch` devuelve la lista de operaciones:

```python
import jsonpatch
antes   = {"library": {"kind-of-blue-1959": {"agregado": True}}}
despues = {"library": {"kind-of-blue-1959": {"agregado": True}, "a-love-supreme-1965": {"agregado": True}}}
patch = jsonpatch.make_patch(antes, despues)
patch.patch   # [{'op': 'add', 'path': '/library/a-love-supreme-1965', 'value': {'agregado': True}}]
```

- Se calcula **una sola vez en la fase 1**, se guarda en la Propuesta y es el mismo patch que se muestra en el diff y que se devuelve en `COMMITTED`.
- Antes de commitear, `confirm_*` vuelve a leer el estado actual y verifica que el patch todavía aplique (`patch.apply(estado_actual)` lanza `JsonPatchConflict` si no aplica). Si la base cambió, la Tool hace `ToolError` y no escribe.
- `generate_test_ops=True` antepone operaciones `test` con el valor viejo, útil como verificación optimista.
- Los ids que contengan `/` o `~` se escapan como `~1` y `~0`. `make_patch` lo hace solo; si armamos paths a mano, hay que escaparlos nosotros.
- En el front, el patch se aplica con `fast-json-patch` o similar. Esa parte no se investigó acá.

## 7. Recomendación para Blue Journey

1. **`fastmcp` 4.2.x** (paquete independiente), Python 3.11 o superior, `pydantic>=2.12`. No usar `mcp.server.fastmcp`.
2. **Servidor MCP en un proceso aparte** con Streamable HTTP en `127.0.0.1:8001/mcp` y `/health` como custom route. Es el **único** proceso que escribe en la Biblioteca. FastAPI es cliente (`fastmcp.Client`) y en los tests se usa `Client(mcp)` en memoria.
3. **Resources:** `bluejourney://album/{album_id}`, `bluejourney://library/{listener_id}` y opcionalmente `bluejourney://albums{?ids*}`, todos con `mime_type="application/json"` y de solo lectura.
4. **Tools tipadas:** lecturas para recomendar, más el par `propose_add_to_library` / `confirm_add_to_library`, con modelos Pydantic de entrada y salida.
5. **Pausa:** tabla `proposals` como **fuente de verdad** (estados y patch), con `UPDATE ... WHERE status=...` atómico, **más** un grafo LangGraph mínimo con un nodo `human_gate` que llama a `interrupt()`, `AsyncPostgresSaver` sobre la misma base y `thread_id = proposal_id`. Así cumplimos la letra de la consigna y la auditoría sigue siendo SQL legible. Si LangGraph trae problemas antes del 16/12, se saca el grafo y el contrato HTTP queda igual (plan B = 5.2).
6. **503:** dependencia `require_mcp` en `/cowork/intent` y `/cowork/approve` (flag + `/health`), `try/except` → 503 en cada llamada MCP, y middleware de guarda en el servidor MCP.
7. **JSON Patch** con `jsonpatch.make_patch`, calculado en la fase 1 y verificado de nuevo en la fase 2.

## 8. Abierto / no verificado

- **Excepción exacta del cliente** de FastMCP 4 cuando el servidor está caído o hay timeout. La doc no la nombra. Hasta probarlo, capturamos `Exception` en la conexión.
- **`fastmcp` 4.x y `langgraph-checkpoint-postgres` 3.2.1 en el mismo entorno** (pydantic, httpx2, psycopg): no lo probamos. Hacer `uv add` de todo junto el 13/12 y fijar versiones en el lock.
- **Templates con query repetible `{?ids*}`:** la doc los describe, pero no indica desde qué versión existen. Probarlo; si falla, usar una lectura por id.
- El ejemplo `PostgresSaver.from_conn_string(...)` sin `with` de la página de *persistence* contradice el README del paquete, que lo usa como context manager. Seguimos el README.
- **Requisitos de Windows** para `psycopg` / `AsyncPostgresSaver` (event loop): no verificados. El backend corre fuera de Docker en las 3 máquinas.
- Si el docente acepta la máquina de estados **sin** `interrupt()` literal: preguntar en la clase 9, junto con la decisión 3.
- Lo que leímos de la spec 2026-07-28 es la página índice (stateless, `server/discover`). No leímos la sección de transporte en detalle.

## Fuentes

- FastMCP en PyPI, 4.2.8 (historial 2.x–4.x): https://pypi.org/project/fastmcp/
- FastMCP — Resources y templates (doc 4.x): https://gofastmcp.com/servers/resources
- FastMCP — Tools: https://gofastmcp.com/servers/tools
- FastMCP — Middleware: https://gofastmcp.com/servers/middleware
- FastMCP — Server y `custom_route`: https://gofastmcp.com/servers/server
- FastMCP — Running the server (transportes): https://gofastmcp.com/deployment/running-server
- FastMCP — Integración con FastAPI: https://gofastmcp.com/integrations/fastapi
- FastMCP — Client y Client tools: https://gofastmcp.com/clients/client y https://gofastmcp.com/clients/tools
- FastMCP — Upgrade de 3 a 4: https://gofastmcp.com/getting-started/upgrading/from-fastmcp-3
- FastMCP — What's new (4.x): https://gofastmcp.com/getting-started/whats-new
- SDK oficial MCP para Python, 2.3.0: https://github.com/modelcontextprotocol/python-sdk y https://pypi.org/project/mcp/
- SDK oficial — Migración v1 → v2 (`FastMCP` → `MCPServer`): https://py.sdk.modelcontextprotocol.io/migration/
- Especificación MCP 2026-07-28: https://modelcontextprotocol.io/specification/latest
- LangGraph — Interrupts (langgraph 1.3.1): https://docs.langchain.com/oss/python/langgraph/interrupts
- LangGraph — Persistence: https://docs.langchain.com/oss/python/langgraph/persistence
- langgraph-checkpoint-postgres 3.2.1 (README): https://github.com/langchain-ai/langgraph/tree/main/libs/checkpoint-postgres y https://pypi.org/project/langgraph-checkpoint-postgres/
- python-json-patch 1.48: https://python-json-patch.readthedocs.io/en/latest/tutorial.html y https://github.com/stefankoegl/python-json-patch
