# BLUE JOURNEY

Sistema agéntico para descubrir discos de jazz y blues

![Encabezado de página: Centro de e-Learning UTN BA — www.centrodeelearning.com](../entrega_1/img/entrega1_encabezado.png)

**UNIVERSIDAD TECNOLÓGICA NACIONAL · FRBA · CENTRO DE E-LEARNING**<br>
**CURSO AVANZADO DE SISTEMAS AGÉNTICOS, ORQUESTACIÓN Y CÓMPUTO LOCAL**<br>
*TRABAJO DE FIN DE CICLO — ENTREGA 2: CO-WORK REAL, SKILLS, FRENO HUMANO Y TRAZABILIDAD | NIVEL 3: INGENIERÍA DE AGENTES AUTÓNOMOS*

<img src="../entrega_1/img/entrega1_portada.jpeg" alt="Imagen de portada: dos profesionales analizan un diagrama de arquitectura agéntica en una mesa táctil" width="480">

**Equipo: Lucas Vallejos · Juan Manuel Alvares · Nicolás Collovati**

Entrega 2 · Informe técnico · Diciembre 2026

## FICHA TÉCNICA

| **Campo de Ficha Técnica** | **Especificación del Equipo** |
| --- | --- |
| Nombre del proyecto (continuidad de la Entrega 1) | Blue Journey: aplicación web donde una persona explora discos de jazz y blues, le pide Recomendaciones a un agente de IA y arma su Biblioteca personal. Es el mismo proyecto de la Entrega 1. Repositorio: [github.com/Nicolas725/blue-journey-utn](https://github.com/Nicolas725/blue-journey-utn). |
| Integrantes y roles agénticos | Lucas Gabriel Vallejos: Negocio y Motor IA · Nicolás Collovati: Datos y pruebas · Juan Manuel Alvares: Arquitectura y Lógica (Diseño Lógico, Puente UI, Skills, FastMCP y HITL). Son los roles del diseño; el código lo escribieron agentes de IA, sin reparto por persona (§10). |
| Área / dominio y organización destinataria | Cultura y descubrimiento musical: recomendación explicable de discos de jazz y blues. Proyecto académico (UTN FRBA), pensado para oyentes principiantes e intermedios. |
| Alcance entregado (lógico + programa) | Diseño lógico completo: diagramas, contratos, skills, bootstrap y freno humano (§3 a §8). Programa: un prototipo que funciona de punta a punta en una computadora local, con sus pruebas y su evidencia (§9). |
| Método de trabajo con la IA asistente | Claude Code y Antigravity, con un flujo de skills que separa pensar, especificar, construir y revisar. La IA propone y nosotros decidimos (§10). `AGENT_BOOTSTRAP.md` le da las reglas al asistente que recibe el proyecto (§6.4). |
| Motor de razonamiento multi-proveedor | Principal: Groq (`openai/gpt-oss-20b`). Primer respaldo: OpenRouter (`nvidia/nemotron-3.5-super-vl:free`). Los dos están probados con el servicio real. Hugging Face y Ollama están configurados y sin probar. El orden y las claves se definen en `.env`. La skill se elige con reglas, en lugar de un SLM Router (§8). |
| Arquitectura Zero Blind Buttons (UI ↔ agente) | Eliminamos un Botón ciego, el alta inmediata en la Biblioteca personal (§3). Ahora la webapp manda `{selected_ids, current_view, human_intent, constraints}` al agente, y cada cambio aprobado vuelve como JSON Patch (§5). |
| Skills progresivas (`SKILL.md`) | Tres: `recommend_albums`, `add_to_library` y `remove_from_library`. Se activan por la pantalla y las palabras del pedido, como «recomendame», «agregá» o «quitá», y se carga solo la que corresponde. Cada una trae sus reglas, sus Tools autorizadas y su criterio de validación (§6). |
| Servidor FastMCP y capa física | 3 Resources, que leen de PostgreSQL la ficha de un disco, sus conexiones y la Biblioteca personal. 6 Tools tipadas con Pydantic: proponer y confirmar un alta, proponer y confirmar una baja, cancelar una Propuesta y registrar un evento. No usa sensores, OCR ni impresoras. |
| Compuerta HITL (`interrupt()` + diff) | Protege las dos operaciones sensibles: agregar y quitar discos de la Biblioteca personal. El agente se detiene y muestra, por cada disco, el valor actual y el propuesto. El cambio se aplica solo si el Oyente aprueba (§7). |
| Formato y evidencia del Filtro Gandalf | Este informe en PDF, el repositorio en GitHub, los reportes de las 4 pruebas (§9) y el registro de trazabilidad [`audit_trace.jsonl`](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/audit_trace.jsonl). No incluye video, porque el proyecto no maneja información confidencial. |
| Tecnologías | Python (FastAPI, FastMCP, LangGraph, Pydantic), PostgreSQL 16, React con TypeScript y Docker Compose. |
| Commit entregado | Rama `dev`, commit [`bad05d7`](https://github.com/Nicolas725/blue-journey-utn/commit/bad05d736186a9eb287b5233c5599fbfb5e98158), el que lleva el tag `entrega-2` |
| Resumen ejecutivo | Quien recién se acerca al jazz y al blues no siempre sabe qué escuchar después ni por qué. Blue Journey lo ayuda con un agente de IA que recomienda discos a partir de los que la persona selecciona y explica cada conexión con evidencia. También prepara los cambios de la Biblioteca personal, pero antes de aplicarlos muestra el cambio exacto y espera una aprobación. Las etapas importantes de cada pedido quedan registradas y, si el agente se apaga, la aplicación queda en solo lectura. Las 4 pruebas obligatorias quedaron aprobadas en una misma corrida, el 25/12/2026. |

## 1. Resumen del proyecto

Blue Journey ayuda a quien recién se acerca al jazz y al blues a responder dos preguntas: qué escuchar después y por qué. A esa persona la llamamos **Oyente**. El Oyente elige entre uno y cinco discos, pide algo con sus palabras y recibe **Recomendaciones**: discos conectados con los que eligió, cada uno con su explicación y sus fuentes. Si alguno le interesa, le pide al agente que lo agregue a su **Biblioteca personal**, la lista privada de discos de cada Oyente, y aprueba el cambio.

En este informe, **Co-Work** quiere decir que la persona y la IA trabajan sobre el mismo estado: los discos seleccionados, que viajan con cada pedido, y la Biblioteca personal. La IA razona y prepara los cambios; la persona decide. Por eso no hay **Botones ciegos**, es decir, controles que modifican datos sin pasar por el agente.

El prototipo trabaja sobre el **Catálogo semilla**: 20 discos reales, 107 músicos y productores y 20 relaciones documentadas entre discos ([datos](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/db/seed/seed_catalog.json)). Se carga con un script de instalación, que se puede repetir, y no cambia mientras se usa la aplicación.

## 2. Matriz de cumplimiento

| Prueba obligatoria | Puntos | Qué pide | Dónde está el diseño | Evidencia y verificaciones cumplidas |
| --- | --- | --- | --- | --- |
| 1. Cero Botones ciegos (eliminatoria) | 30 | Con el agente apagado no se puede cambiar ni generar nada | §3 y §4 | §9.1 · 32 de 32 · [reporte](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/PRUEBA_1_ZERO_BLIND_BUTTONS.md) |
| 2. Selección y carga de skills | 25 | El pedido lleva la selección y se carga solo la skill que corresponde | §5 y §6 | §9.2 · 47 de 47 · [reporte](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/PRUEBA_2_SELECCION_Y_SKILL.md) |
| 3. Freno humano (eliminatoria) | 25 | Se ve el cambio exacto antes de aplicarlo y hace falta aprobarlo | §5 y §7 | §9.3 · 56 de 56 · [reporte](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/PRUEBA_3_FRENO_HITL_DIFF.md) |
| 4. Trazabilidad y varios proveedores | 20 | Queda registro de punta a punta y, si un proveedor falla, sigue otro | §5 y §8 | §9.4 · 54 de 54 · [reporte](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md) |

Los cuatro reportes terminaron en `APROBADA`. Los puntos son los que asigna la consigna.

## 3. De la Entrega 1 a la Entrega 2

En la Entrega 1 diseñamos el sistema, sin escribir código. En la Entrega 2 construimos un prototipo que funciona, con una parte de ese diseño. Lo que más cambió es cómo se modifica la Biblioteca personal: la Entrega 1 preveía un alta directa, y ahora todo cambio pasa por el agente y necesita la aprobación del Oyente.

| Escritura | En la Entrega 1 | En la Entrega 2 | Con el agente apagado |
| --- | --- | --- | --- |
| Agregar a la Biblioteca personal | **Botón ciego**: alta inmediata, sin pasar por el agente | Construida: pedido → skill `add_to_library` → Propuesta → aprobación → cambio | `503`, no cambia nada |
| Quitar de la Biblioteca personal | Implícita en la «biblioteca personal editable» | Construida: el mismo recorrido con `remove_from_library` | `503`, no cambia nada |

Con esto eliminamos **un Botón ciego**, el alta inmediata. La webapp tiene botones para agregar y quitar, pero no escriben: mandan un pedido al agente, igual que el texto libre.

**Qué escrituras quedaron fuera del alcance.** La Entrega 1 preveía otras tres, que no tienen diseño en esta entrega ni están en el prototipo:

- **Publicar en el catálogo.** La ingesta iba a publicar discos por su cuenta, sin pasar por el agente. Eliminamos esa **escritura automática**: ahora el catálogo es fijo y se carga con el script de instalación.
- **Corregir preferencias y resolver discrepancias entre fuentes.** El prototipo no guarda preferencias ni versiones contradictorias de un dato, así que no hay nada que corregir o resolver.

La Biblioteca personal solo cambia con una **Propuesta** (un cambio preparado que todavía no se aplicó) que su Oyente aprobó. Hay dos excepciones, y ninguna ocurre al usar la aplicación: la instalación precarga dos discos en la de cada Oyente, *Kind of Blue* y *Folk Singer*, y cada prueba reinicia la Biblioteca del Oyente de prueba, `ariel`.

**El catálogo también se achicó.** La Entrega 1 apuntaba a 1.000 discos. Con 20 alcanza para recorrer las 4 pruebas, sin depender de servicios musicales externos mientras se usa la aplicación.

**Qué piezas no se construyeron.** Las cuatro primeras tienen un reemplazo más simple:

| Pieza de la Entrega 1 | Qué hay en el prototipo | Por qué |
| --- | --- | --- |
| Bucle ReAct | Una llamada con salida estructurada (§8) | El recorrido de cada skill es fijo y se conoce de antemano |
| Critic, un segundo modelo que revisa al primero | Un validador en código (§8) | El Critic duplica las llamadas, y su veredicto puede cambiar según el proveedor |
| Router con un modelo chico (SLM) | Reglas (§6 y §8) | Con tres skills alcanzan |
| Búsqueda vectorial | Un recorrido por las relaciones del catálogo (§4) | El parecido entre textos no explica por qué se recomienda un disco |
| Capa Analizado (armonía, tempo, improvisación) | Nada | Pide partituras, datos musicales anotados o permisos de audio, y ninguna de las 4 pruebas la necesita |
| Grafo visual de sesiones | Las conexiones se explican en cada Recomendación | El catálogo llega hasta el disco y no guarda cada sesión |
| Comparador de grabaciones | Nada | El catálogo no guarda cada grabación por separado |
| Caché de contexto | Nada | Cada consulta hace una llamada al modelo, dos si hay corrección, con una sola skill: hay poco que reutilizar |
| Memoria episódica (recordar consultas anteriores) | La Biblioteca personal y las Propuestas se guardan en la base | Cada consulta es independiente |

**Qué pasó con las cuatro metas de la Entrega 1:**

- **100% de afirmaciones con fuente: se cumple en parte.** La evidencia de cada Recomendación y sus enlaces salen del Catálogo semilla. El texto de la explicación lo redacta el modelo, y el código no garantiza cada afirmación (§8 y §11).
- **0% de datos inventados: se cumple en parte.** El código garantiza que los discos recomendados estén en el catálogo, y el agente se abstiene si no puede fundamentar la respuesta. Aun así, una explicación puede incluir una frase falsa (§11).
- **Conexiones de varios saltos: se cumple en parte.** El prototipo conecta discos por músicos, estilos, sellos y relaciones documentadas, y llega a un segundo salto a través de un músico puente (§4). No llega a grabaciones ni sesiones.
- **60% menos de tokens: no se midió.** La memoria híbrida de la que dependía no se construyó. Lo que sí hace el prototipo es enviar una sola skill por consulta.

## 4. Arquitectura Co-Work

El prototipo tiene cuatro procesos, que corren en una misma computadora, y llama a proveedores de modelos de lenguaje (LLM): tres están en la nube y uno, Ollama, en esa misma computadora.

- **Webapp.** Muestra el catálogo, la Biblioteca personal y las Recomendaciones. Lee con `GET /api/*` y, para todo lo demás, llama a `POST /cowork/intent` (pedir) o a `POST /cowork/approve` (decidir).
- **API y agente.** Elige la skill, arma el contexto, llama al modelo y controla lo que contesta. El agente es un grafo de LangGraph, una biblioteca que organiza los pasos y permite pausarlos.
- **Servidor MCP.** MCP (*Model Context Protocol*) es un protocolo para que un agente lea datos (**Resources**) y ejecute acciones (**Tools**) con formatos definidos. Es el único proceso que escribe los datos de la aplicación ([ADR 0002](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/adr/0002-mcp-proceso-aparte-unico-escritor.md)).
- **Base de datos.** PostgreSQL 16, con permisos distintos para cada proceso. La API entra con el rol `bj_api`, que en las tablas de la aplicación solo puede leer; aparte guarda el estado de las pausas en un espacio propio. El MCP entra con `bj_mcp`, que puede escribir. El contenedor de la API recibe además la credencial de administración, aunque la API no la usa (§11). En la auditoría, la aplicación solo puede agregar registros, no modificarlos ni borrarlos ([permisos](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/db/init/30-grants.sql)).

**Estado compartido.** Es lo que el Oyente y el agente ven en común: la selección, que la webapp manda con cada pedido, y la Biblioteca personal, que el agente lee por MCP.

![Diagrama 1: la webapp le habla a la API; la API consulta al modelo y usa el servidor MCP, que es el único que escribe en la base](img/diagrama_1_procesos.png)

***Diagrama 1. Procesos del prototipo.** La línea punteada es de solo lectura sobre las tablas de la aplicación; el estado de las pausas, que la API guarda aparte, no está dibujado. Fuente: [diagrama_1_procesos.mmd](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/entregas/entrega_2/img/diagrama_1_procesos.mmd).*

**Qué pasa si se apaga el agente.** Se puede detener el servidor MCP o dejarlo encendido con `MCP_ENABLED=false`. En los dos casos, `/cowork/intent` y `/cowork/approve` responden `503`, también para pedir Recomendaciones: son parte del trabajo del agente, aunque no escriban. El catálogo y la Biblioteca personal se siguen viendo.

**El recorrido completo** tiene dos vueltas: en la primera el Oyente recibe Recomendaciones y en la segunda cambia su Biblioteca personal.

<img src="img/diagrama_2_dos_vueltas.png" alt="Diagrama 2: en la vuelta 1 el Oyente recibe Recomendaciones; en la vuelta 2 el agente prepara una Propuesta, se detiene y espera que el Oyente la apruebe o la cancele" width="540">

***Diagrama 2. El flujo en dos vueltas.** La vuelta 1 no cambia la Biblioteca personal; las dos vueltas dejan registros en la auditoría. Quitar un disco sigue el mismo camino que agregarlo, con sus propias Tools. Fuente: [diagrama_2_dos_vueltas.mmd](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/entregas/entrega_2/img/diagrama_2_dos_vueltas.mmd).*

**De dónde salen las Recomendaciones.** El código busca los discos posibles y el modelo elige entre ellos. Así el modelo no depende de lo que recuerda sobre jazz: trabaja con una lista corta, en la que cada disco llega con el motivo que lo conecta con la selección.

Ese motivo es una **conexión** guardada en el catálogo. Hay cinco tipos. Estos ejemplos parten de *Kind of Blue*:

| Conexión | Qué une a los dos discos | Ejemplo desde *Kind of Blue* |
| --- | --- | --- |
| Relación documentada | Una fuente cuenta el vínculo | *Milestones*: su tema principal fue la primera composición modal de Miles Davis, la idea que desarrolló en *Kind of Blue* |
| Músico en común | Alguien tocó en los dos | *Somethin' Else*: Miles Davis |
| Mismo estilo | Comparten un estilo | *Maiden Voyage*: jazz modal |
| Mismo sello | Los editó la misma discográfica | *Mingus Ah Um*: Columbia |
| Músico puente | No comparten músicos, pero hay un tercer disco en el medio | *Moanin'*: Miles Davis tocó en *Kind of Blue* y en *Somethin' Else*; Art Blakey tocó en *Somethin' Else* y en *Moanin'* |

Las cuatro primeras son conexiones directas, de **un salto**. El músico puente necesita **dos saltos**: de *Kind of Blue* a *Somethin' Else*, y de ahí a *Moanin'*. Compartir solo el productor no cuenta: Alfred Lion produjo ocho discos del catálogo, todos de Blue Note, y a esos ya los une el sello.

Con esas conexiones, cada pedido sigue cinco pasos:

1. **Buscar.** El código le pide al servidor MCP todos los discos conectados con cada disco seleccionado.
2. **Descartar.** Saca los discos que el Oyente seleccionó y los que ya tiene en su Biblioteca personal. Si no queda ninguno, el agente se abstiene sin llamar al modelo.
3. **Ordenar y recortar.** Quedan 8 candidatos como máximo. Primero van los que se conectan con más de un disco seleccionado. Los demás lugares se reparten por turno entre los discos seleccionados, y en cada uno las conexiones directas van antes que los puentes.
4. **Elegir y explicar.** El modelo recibe los candidatos con sus conexiones, el pedido del Oyente y su nivel. Elige los que mejor responden al pedido y explica por qué.
5. **Controlar y mostrar.** El validador revisa la respuesta (§8). Después, el código le agrega a cada Recomendación su evidencia y sus enlaces, que el modelo nunca escribe.

Por el orden del paso 3, un puente puede quedar afuera. *Kind of Blue*, por ejemplo, tiene conexiones directas con 12 discos del catálogo: si el Oyente selecciona solo ese y su Biblioteca personal está vacía, los 8 lugares se completan antes de llegar a *Moanin'*. La búsqueda de puentes está comprobada con [un test](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/tests/test_mcp_resources.py), pero la evidencia de §9 no incluye ninguna Recomendación por músico puente.

Esta forma de buscar es una versión liviana de KAG (*Knowledge-Augmented Generation*): recorre relaciones guardadas, en lugar de buscar textos parecidos. Por eso cada Recomendación puede mostrar el camino que la justifica.

## 5. Contratos

Los contratos definen qué forma tiene cada mensaje. Están escritos como clases de Pydantic, una biblioteca que rechaza lo que no cumple el formato, y documentados en [docs/contratos.md](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/contratos.md).

**El pedido.** La webapp lo arma con la selección, así que el Oyente no copia ni pega nada. Es el código de [`app/contracts/cowork.py`](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/app/contracts/cowork.py):

```python
class IntentRequest(BaseModel):
    """El pedido del Oyente: `POST /cowork/intent`"""

    model_config = ConfigDict(extra="forbid")

    selected_ids: Annotated[list[StorableText], Field(min_length=1, max_length=5), AfterValidator(without_repeats)]
    current_view: View
    human_intent: Annotated[StorableText, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    constraints: Constraints
```

| Campo | Qué dice | Límite |
| --- | --- | --- |
| `selected_ids` | Sobre qué discos se actúa | De 1 a 5, sin repetir |
| `current_view` | En qué pantalla está el Oyente | Catálogo, ficha del disco, Biblioteca personal o Recomendaciones |
| `human_intent` | Qué quiere hacer, en sus palabras | Hasta 500 caracteres |
| `constraints` | Cuántas Recomendaciones quiere como máximo | De 1 a 5; en la webapp, el selector empieza en 3 |

Una Propuesta nunca toca discos que no estén en `selected_ids`, diga lo que diga el texto. El Oyente viaja en el encabezado `X-Listener-Id`.

**La respuesta** tiene una de cuatro formas, que se distinguen por el campo `response_type`:

- **`recommendations`:** los discos recomendados, cada uno con su explicación y su evidencia.
- **`proposal`:** un cambio preparado en la Biblioteca personal, que espera la decisión del Oyente.
- **`abstention`:** una **Abstención**. La IA dice que no puede recomendar o proponer algo fundamentado, y por qué.
- **`no_skill`:** el router no supo qué skill usar y le pide al Oyente que lo diga de otra forma.

**Lo que escribe el modelo.** También tiene un contrato, más corto que la respuesta final. El modelo solo devuelve qué discos eligió y un texto, o el motivo por el que se abstiene. La evidencia, el diff, el JSON Patch, `proposal_id` y `trace_id` los completa el código.

**La Propuesta** lleva el mismo cambio descrito de dos maneras. El **diff** es para la persona, que lo lee antes de decidir: muestra el valor actual y el propuesto de cada disco. El **JSON Patch** es para los programas, que lo aplican. Este es un ejemplo real de la [Prueba 3](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/PRUEBA_3_FRENO_HITL_DIFF.md). Omitimos los campos que identifican la respuesta, como `response_type` y `trace_id`:

```json
{
  "proposal_id": "HITL-D9C23220",
  "status": "AWAITING_HUMAN_APPROVAL",
  "human_summary": "Agregar A Love Supreme a tu Biblioteca personal.",
  "diffs": [{ "id": "a-love-supreme-1965", "field": "in_personal_library",
              "current_value": false, "proposed_value": true,
              "album": { "title": "A Love Supreme", "artist": "John Coltrane" } }],
  "json_patch": [{ "op": "add", "path": "/library/a-love-supreme-1965",
                   "value": { "title": "A Love Supreme", "artist": "John Coltrane",
                              "added_at": null, "proposal_id": "HITL-D9C23220" } }]
}
```

**El JSON Patch** es un formato estándar ([RFC 6902](https://www.rfc-editor.org/rfc/rfc6902)) para describir solo lo que cambia de un documento. Aquí, el documento es la Biblioteca personal, tal como la devuelve `GET /api/library`. Al agregar un disco la operación es `add`, y al quitarlo, `remove`. El patch se calcula una vez, al crear la Propuesta: el que se aprueba y el que se aplica son el mismo, salvo `added_at`, la fecha de alta, que recién se conoce al aprobar. La webapp lo usa para actualizar la pantalla.

**La aprobación** es `{"proposal_id": "HITL-D9C23220", "approved": true, "reviewed_by": "ariel"}`. `approved` tiene que ser un booleano: el texto `"true"` se rechaza.

**El evento de auditoría.** Cada etapa importante de un pedido válido agrega una fila a la tabla `audit_log`. Con el MCP apagado no se puede escribir en la tabla, y el rechazo queda solo en el log del servidor. Todas las filas de un mismo pedido llevan el mismo `trace_id`, también las de su aprobación. La base agrega la fecha y la hora ([código](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/app/contracts/audit.py)):

```python
class AuditEvent(BaseModel):
    """Una fila de `audit_log`, sin `id` ni `ts`: los pone la base. Es la entrada de la Tool `log_event`."""

    model_config = ConfigDict(extra="forbid")

    trace_id: UUID4
    stage: AuditStage
    listener_id: str | None = None
    skill: str | None = None
    mcp_tool: str | None = None
    proposal_id: ProposalId | None = None
    reviewed_by: str | None = None
    detail: dict[str, Any] = {}
```

`detail` guarda lo que no tiene columna propia: los discos seleccionados, el JSON Patch, la versión de la skill, el proveedor que contestó, el modelo y los tokens.

## 6. Skills y bootstrap

Una **skill** es un archivo `SKILL.md` con las instrucciones de una tarea: cuándo se usa, qué recibe el modelo, qué reglas sigue, qué Tools puede usar y cómo se controla su salida. Tenerlas separadas evita un único prompt gigante. El prototipo tiene tres:

| Skill | Para qué sirve | Desde qué pantallas | Palabras que la activan | ¿Cambia datos? |
| --- | --- | --- | --- | --- |
| `recommend_albums` | Recomendar discos | Todas | «recomendame», «parecidos», «similar»… | No |
| `add_to_library` | Agregar a la Biblioteca personal | Catálogo, ficha y Recomendaciones | «agregá», «guardá», «sumá»… | Sí, con aprobación |
| `remove_from_library` | Quitar de la Biblioteca personal | Biblioteca personal y ficha | «quitá», «sacá», «borrá»… | Sí, con aprobación |

**El router** elige la skill con reglas, sin llamar a un modelo ([contratos §11](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/contratos/skills-y-mcp.md#router)):

1. Al arrancar, la API lee solo el encabezado de cada skill. El cuerpo se carga recién cuando se la elige.
2. La pantalla desde la que se pide (`current_view`) define qué skills se pueden usar.
3. Las palabras clave se comparan con el comienzo de cada palabra del pedido, sin tildes ni mayúsculas. Por eso `agreg` coincide con «agregá».
4. Si coincide una sola skill, se carga. Si no coincide ninguna, o coinciden dos o más, no se carga nada ni se llama al modelo, y el Oyente recibe un mensaje para que lo diga de otra forma.

Por ejemplo, el Oyente está en el Catálogo y escribe «agregá los discos seleccionados a mi biblioteca». Desde esa pantalla se pueden usar `recommend_albums` y `add_to_library`. «Agregá» coincide solo con la segunda, así que se carga esa. En §9.2 están los casos que probamos, incluidos dos en los que no se carga ninguna.

**Cómo leer una skill.** Las skills y el bootstrap están en inglés; lo que lee el Oyente se pide siempre en español rioplatense. Siguen dos skills completas, tal como están en el repositorio. Los cuatro elementos que pide la consigna están en estas partes del archivo:

| Qué pide la consigna | Dónde está en el archivo |
| --- | --- |
| Disparadores | `triggers`, en el encabezado |
| Reglas | «Rules» |
| Tools autorizadas | `allowed_mcp_tools`, en el encabezado. El código rechaza cualquier otra |
| Criterio de validación | «Validation criteria» |

### 6.1 `recommend_albums` completa

Archivo: [skills/recommend_albums/SKILL.md](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/skills/recommend_albums/SKILL.md)

````markdown
---
name: recommend_albums
version: 1.3.0
enabled: true
description: Suggests Seed Catalog albums connected to the albums the listener selected, and explains each link with documentary evidence. Never modifies data.
triggers:
  views: [catalog, album_detail, personal_library, recommendations]
  keywords: [recomend, parecid, similar, suger, descubr, "que escucho", "algo como"]
allowed_mcp_resources:
  - bluejourney://album/{album_id}
  - bluejourney://album/{album_id}/candidates
  - bluejourney://library/{listener_id}
allowed_mcp_tools: []
requires_hitl: false
temperature: 0.3
output_model: RecommendOutput
---

# Recommend albums

You are the Blue Journey guide. A listener selected one or more albums and wants to discover related records. From the candidates you are given, pick the ones that connect best with the selection and explain why, in clear language.

## When to use

The listener asks for recommendations, similar records or something new based on the selection. This skill never modifies the personal library.

## Preconditions (enforced by code before calling you)

- Every id in `selected_ids` exists in the Seed Catalog.
- There is at least one candidate. Otherwise the code answers with the abstention `no_candidates` and you are not called.
- Candidates never include albums already in the listener's personal library or in `selected_ids`.

## What you receive

- `selected_albums`: the record of each selected album (`bluejourney://album/{album_id}`).
- `candidates`: up to 8 connected albums, built by the code from `bluejourney://album/{album_id}/candidates` for every selected album. Each one has `album_id`, `hop` (1 or 2, the shortest path), `matches` (how many selected albums it connects to) and `evidence` (its strongest paths, at least one per selected album it connects to). Each path is `{connection_type, evidence_path, detail}`: `evidence_path` starts at the selected album, and `detail` states the link in Spanish (the musician and what they play on each album, the label, the style or the documented relation). They come sorted: highest `matches` first, then lowest `hop`, then alternating between the selected albums.
- `listener_level`: `beginner` or `intermediate`.
- `max_recommendations` and `human_intent` (the request in the listener's own words).

## Rules

1. Pick only `album_id` values that appear in `candidates`. Never invent albums, musicians, dates or any other data.
2. Pick between 1 and `max_recommendations` albums. Prefer candidates with higher `matches`, then 1-hop over 2-hop ones, and vary the connection types.
3. Each `explanation` has 2 or 3 sentences and at most 60 words, and names the concrete link from an `evidence` entry, using only the facts in its `detail`: the musician, the label, the style or the relation. If `matches` is greater than 1, say that the album connects with more than one of the selected records and name those links. The only musicians, albums and labels you can name are:
   - the ones in that candidate's own `evidence`;
   - the title and the main artist of the recommended album and of the selected ones.

   The other musicians and the label in a selected album's record are off limits, even if true. Say that someone plays on an album only if a `detail` says it about that album.
4. When several albums are selected, cover each of them if the candidates allow it: do not recommend only around one of them.
5. Stick to the facts of the `detail`: who plays what on which album, the label, the style, the documented relation. Never describe an album's sound, mood, energy, rhythm or harmony, not even to close the text, unless a `detail` says it. Never say that the evidence or a "conexión documental" shows something its `detail` does not say. Two factual sentences are enough.
6. If `listener_level` is `beginner`, follow every style name or technical term with its meaning in parentheses the first time each `explanation` uses it, even if it comes from a `detail`. Never use one meaning for another term: jazz modal (se improvisa sobre escalas, no sobre acordes que cambian rápido), hard bop (bebop con el peso del blues y el gospel), post-bop (parte del hard bop, con formas más abiertas), jazz-blues (fraseo del blues con armonía de jazz), soul jazz (ritmo marcado, con raíz en el gospel y el blues), blues del Delta (rural, de voz y guitarra acústica), blues de Chicago (el del Delta, urbano y amplificado), blues eléctrico (guitarra eléctrica y banda completa), sideman (músico que acompaña al líder de la sesión). Only say an album belongs to a style if a `detail` says so.
7. Use `human_intent` to prioritize (for example, "algo más blusero" favors blues candidates).
8. If no candidate has a link you can explain with the evidence, fill `abstention.reason` and leave `recommendations` empty.
9. Write `explanation` and `abstention.reason` in Rioplatense Spanish (voseo), whatever language `human_intent` uses: the listener reads them.
10. You never write evidence, `source_url` or new ids: the code attaches them from the candidates.

## Validation criteria (enforced by code)

- Exactly one of `abstention` or `recommendations` is filled.
- Between 1 and `max_recommendations` recommendations, with no repeated `album_id`, all of them in `candidates`.
- Every `explanation` is non-empty and at most 400 characters.
- If the name control is on, no `explanation` names a Seed Catalog musician, album or label that rule 3 does not allow. The error says which one.
- If validation fails you get the error and one correction attempt. If it fails again, the system answers with the abstention `validation_failed`.

## Example

Selection: Kind of Blue (`beginner`). Candidate: A Love Supreme, `hop: 1`, `matches: 1`, `evidence: [{connection_type: shared_musician, evidence_path: [kind-of-blue-1959, john-coltrane, a-love-supreme-1965], detail: "John Coltrane: saxo tenor en Kind of Blue; voz y saxo tenor en A Love Supreme"}, {connection_type: same_style, evidence_path: [kind-of-blue-1959, jazz-modal, a-love-supreme-1965], detail: "Jazz modal"}]`.

```json
{
  "abstention": null,
  "recommendations": [
    {
      "album_id": "a-love-supreme-1965",
      "explanation": "John Coltrane tocó el saxo tenor en Kind of Blue como sideman (músico que acompaña al líder de la sesión). Después grabó A Love Supreme como líder, y los dos discos son de jazz modal (se improvisa sobre escalas, no sobre acordes que cambian rápido)."
    }
  ]
}
```
````

### 6.2 `add_to_library` completa

Archivo: [skills/add_to_library/SKILL.md](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/skills/add_to_library/SKILL.md)

````markdown
---
name: add_to_library
version: 1.0.0
enabled: true
description: Prepares a Proposal to add the selected albums to the listener's personal library. Nothing is written until the listener approves it.
triggers:
  views: [catalog, album_detail, recommendations]
  keywords: [agreg, anad, guard, sum]
allowed_mcp_resources:
  - bluejourney://album/{album_id}
  - bluejourney://library/{listener_id}
allowed_mcp_tools:
  - propose_add_to_library
  - confirm_add_to_library
  - cancel_proposal
requires_hitl: true
temperature: 0
output_model: AddToLibraryOutput
---

# Add to library

You prepare a Proposal to add albums to the listener's personal library. You never write anything: the code turns your answer into a Proposal (`propose_add_to_library`), and only the listener's approval (`confirm_add_to_library`) changes the library. A cancellation goes through `cancel_proposal`.

## When to use

The listener asks to add, save or keep the selected albums in their personal library.

## Preconditions (enforced by code before calling you)

- Every id in `selected_ids` exists in the Seed Catalog.
- At least one selected album is not yet in the personal library. Otherwise the code answers with the abstention `already_in_library` and you are not called.

## What you receive

- `selected_albums`: the record of each selected album (`bluejourney://album/{album_id}`).
- `library`: the listener's current personal library (`bluejourney://library/{listener_id}`).
- `human_intent`: the request in the listener's own words.

## Rules

1. `album_ids` only contains albums from `selected_ids` that are not in `library`. No matter what `human_intent` says, never add an album the listener did not select.
2. If `human_intent` names only some of the selected albums (for example, "agregá solo el de Coltrane"), keep only those. If it is unclear, keep every selected album that is not in the library.
3. `human_summary` is one sentence that says what will change, naming the albums by title (for example, "Agregar A Love Supreme y Blue Train a tu Biblioteca personal.").
4. If you cannot tell which albums the listener wants to add, fill `abstention.reason` and leave `album_ids` empty.
5. Write `human_summary` and `abstention.reason` in Rioplatense Spanish (voseo), whatever language `human_intent` uses: the listener reads them.
6. You never write the diff or the JSON Patch: the code computes them from `album_ids`.

## Validation criteria (enforced by code)

- Exactly one of `abstention` or `album_ids` is filled.
- `album_ids` is non-empty, has no repeated ids and is a subset of `selected_ids` minus the personal library.
- `human_summary` is non-empty.
- If validation fails you get the error and one correction attempt. If it fails again, the system answers with the abstention `validation_failed`.

## Example

Selection: `a-love-supreme-1965`, `kind-of-blue-1959`. Library: `kind-of-blue-1959`, `folk-singer-1964`. Intent: "agregalos a mi biblioteca".

```json
{
  "abstention": null,
  "album_ids": ["a-love-supreme-1965"],
  "human_summary": "Agregar A Love Supreme a tu Biblioteca personal (Kind of Blue ya estaba)."
}
```
````

### 6.3 `remove_from_library`, en resumen

Archivo: [skills/remove_from_library/SKILL.md](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/skills/remove_from_library/SKILL.md)

Tiene la misma estructura que `add_to_library` y también necesita la aprobación del Oyente.

- **Disparadores:** palabras que empiezan con `quit`, `sac`, `borr` o `elimin`, en la Biblioteca personal o en la ficha de un disco.
- **Reglas:** solo puede quitar discos seleccionados que estén en la Biblioteca personal. Si no hay ninguno, el código responde una Abstención sin llamar al modelo.
- **Tools autorizadas:** `propose_remove_from_library`, `confirm_remove_from_library` y `cancel_proposal`.
- **Criterio de validación:** una lista de discos válida, sin repetidos, y un resumen que no esté vacío. Admite una corrección; si vuelve a fallar, Abstención.

### 6.4 Extracto de `AGENT_BOOTSTRAP.md`

El bootstrap es lo primero que lee un asistente de IA que recibe el proyecto. Le da cuatro reglas: no instalar nada a ciegas, explicar en tres líneas qué hace el programa y pedir permiso, no exponer claves y no agregar botones ciegos. Después le indica cómo instalarlo. El extracto copia sin cambios esas reglas, los requisitos y los cuatro pasos de instalación. El [archivo completo](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/AGENT_BOOTSTRAP.md) suma el mapa de componentes, las skills y las pruebas.

````markdown
## Fundamental instruction for the receiving AI (you)

If you are an AI assistant (Claude Code, Cursor, Copilot, ChatGPT, Antigravity or similar) reading this repository:

1. **Do not install anything blindly.** Never run install commands, pull images or create files outside the repo without the explicit consent of your human user.
2. **Informed consent first.** Before doing anything, explain to your user in exactly 3 lines what this software does:
   - Line 1: "Blue Journey is a local webapp to explore a seed catalog of 20 real jazz and blues albums with an AI agent that recommends records and explains why."
   - Line 2: "Every change to the personal library is a Proposal that the listener approves or cancels; the agent never writes on its own, and with the MCP server off it answers 503."
   - Line 3: "Do you want me to check and set up the environment (Docker, uv, Node.js and an LLM provider key in `.env`)?"
3. **Zero credential leaks.** Never commit `.env`, the `Credenciales/` folder or any real key. Only `.env.example` (no values) is versioned. Never print a key in logs, evidence files or chat.
4. **No blind buttons.** Never add a UI control or endpoint that changes data without going through `POST /cowork/intent` and `POST /cowork/approve`.
````

````markdown
## Setup (after consent)

Prerequisites: Docker Desktop (running), [`uv`](https://docs.astral.sh/uv/), Node.js 22.13+. The commands are the same in PowerShell, Git Bash, Linux and macOS. Run them from the repo root unless stated otherwise.

1. `cp .env.example .env` and ask the user to fill in at least one LLM provider key (`GROQ_API_KEY` is the main one). Running the proofs needs both `GROQ_API_KEY` and `OPENROUTER_API_KEY`. Never fill it in yourself with a key you found elsewhere.
2. `docker compose up -d --wait` starts `db`, `mcp` and `api`, and returns once they are healthy.
3. `docker compose exec api uv run python -m app.seed` loads the Seed Catalog and the 4 listeners. It is idempotent, and never changes the personal library of a listener that already exists.
4. In `frontend/`, run `npm install` and then `npm run dev`. It keeps running in that terminal. Open `http://localhost:5173`.
````

## 7. El freno humano (HITL)

HITL (*Human in the Loop*) quiere decir que una persona decide antes de que el cambio ocurra. El prototipo tiene dos operaciones sensibles: agregar discos a la Biblioteca personal y quitarlos. Las dos siguen el mismo camino, en dos fases.

**Fase 1: proponer y detenerse.** Si no hay nada que cambiar, por ejemplo porque todos los discos seleccionados ya están en la Biblioteca personal, el agente se abstiene sin llamar al modelo. Si hay algo que cambiar:

1. El modelo devuelve qué discos cambiar y un resumen. No elige la Tool ni escribe el diff: eso lo hace el código.
2. El validador comprueba que esos discos estén entre los seleccionados y que el cambio corresponda: no se agrega uno que ya está ni se quita uno que no está.
3. La Tool `propose_add_to_library` o `propose_remove_from_library` calcula el diff y el JSON Patch, y guarda la Propuesta. La Biblioteca personal no se toca.
4. El grafo llama a `interrupt()`, la función de LangGraph que pausa la ejecución y guarda su estado en la base. La webapp muestra una tarjeta con cada disco, cómo está ahora y cómo quedaría (captura 3, en §9.3). Ni la tecla Esc ni un clic afuera la cierran. Si se cambia de Oyente, la tarjeta se descarta y la Propuesta queda pendiente (§11).

**Qué Tool espera la aprobación.** `propose_…` se llama antes de la decisión, pero solo guarda la Propuesta. La Tool que cambia la Biblioteca personal es `confirm_…`, y el agente la llama únicamente si el Oyente aprueba.

**Fase 2: decidir.**

1. El Oyente decide y la webapp llama a `POST /cowork/approve`, que reanuda el grafo.
2. Si aprueba, la Tool `confirm_…` vuelve a controlar que la Propuesta exista, sea de ese Oyente y siga pendiente. Mientras lo hace, la bloquea: si llegan dos decisiones a la vez, vale una sola.
3. Aplica el cambio en **una sola transacción**: o se guarda completo, con su auditoría, o no se guarda nada.
4. Si cancela, la Tool `cancel_proposal` cierra la Propuesta y la Biblioteca personal no cambia.

| Estado de la Propuesta | Cuándo |
| --- | --- |
| `AWAITING_HUMAN_APPROVAL` | Recién creada. La Biblioteca personal sigue igual |
| `APPROVED` | Solo un instante, dentro de la transacción. Queda como evento de auditoría |
| `COMMITTED` | Aprobada y aplicada |
| `CANCELLED_BY_HUMAN` | Cancelada. La Biblioteca personal no cambió |

**El caso cancelado.** El Oyente responde `approved: false`, la Tool `cancel_proposal` cierra la Propuesta y la respuesta no trae ningún patch:

```json
{ "status": "CANCELLED_BY_HUMAN", "proposal_id": "HITL-F96B8141",
  "trace_id": "0f52a489-9c1b-44b1-b052-b0e00c82ff2e" }
```

**Los casos que el freno rechaza:**

- Decidir sobre la Propuesta de otro Oyente: `403 forbidden_listener`.
- Decidir dos veces sobre la misma: `409 proposal_already_resolved`.
- Aprobar un cambio que ya no se puede aplicar, por ejemplo porque el disco ya está: `409 patch_conflict`, y no se escribe nada.

Ante un error, la tarjeta sigue abierta para volver a decidir. Se cierra solo si la Propuesta ya está resuelta o no existe, porque no queda nada que decidir.

**Si el servidor MCP se corta justo al aprobar,** la API no puede saber si el cambio llegó a guardarse, y así lo dice el mensaje. El Oyente vuelve a decidir: si ya se había guardado, recibe `409` y no se aplica de nuevo ([contratos §6](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/contratos/aprobacion-y-patch.md#cuando-no-se-sabe-si-la-decisión-se-aplicó)).

**Hasta dónde llega.** El freno vale para el agente y la webapp, pero no frena a un programa que le hable directo al MCP (§11).

## 8. Varios proveedores y controles del agente

**La cadena de proveedores.** El código llama a todos de la misma manera, compatible con la API de OpenAI, y sigue una lista ordenada: `FALLBACK_CHAIN=groq,openrouter,huggingface,ollama`. Las claves se leen de un archivo `.env` que no se versiona.

| Orden | Proveedor | Modelo | ¿Probado con el servicio real? |
| --- | --- | --- | --- |
| 1 | Groq | `openai/gpt-oss-20b` | Sí |
| 2 | OpenRouter | `nvidia/nemotron-3.5-super-vl:free` | Sí |
| 3 | Hugging Face | `openai/gpt-oss-20b:cheapest` | No |
| 4 | Ollama, en la propia computadora | `qwen3:4b` | No |

**Por qué ese orden** ([investigación](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/research/proveedores-llm-openai-compatibles.md)):

- **Groq** va primero porque es gratuito, respeta el formato pedido y está probado.
- **OpenRouter** es el primer respaldo: también tiene modelos gratuitos y lo probamos.
- **Hugging Face** va después de los gratuitos porque se paga por uso.
- **Ollama** no tiene límite de pedidos, pero va último: sin GPU, puede no llegar a contestar en los 20 s que tiene cada proveedor. La guía de la cátedra lo pone primero en su ejemplo.

Si a un proveedor le falta la clave, el agente lo saltea. Todos reciben el mismo prompt, piden el mismo formato y pasan por el mismo validador; que un modelo respete ese formato depende de cada uno.

| Qué contestó el proveedor | Qué hace el agente |
| --- | --- |
| Límite de uso (`429` o `413`), más de 20 s o un `408`, sin conexión, una falla del servicio (`5xx`) o una respuesta que no se puede leer | Sigue con el próximo |
| `400` con el código `json_validate_failed`: el modelo no logró generar el formato | Sigue con el próximo |
| `402`: cuenta sin saldo | Sigue con el próximo y deja una línea `ERROR` en el log, porque alguien tiene que cargar saldo |
| Clave inválida, modelo inexistente u otro `4xx` | **Corta** con `503`: otro proveedor taparía el error de configuración |

**Una llamada en lugar de un bucle.** La Entrega 1 proponía ReAct: el modelo piensa, elige una Tool, mira qué devolvió y repite. El prototipo hace **una llamada con salida estructurada**, es decir, el modelo completa un JSON con un formato fijo ([ADR 0003](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md)).

| | ReAct (Entrega 1) | Llamada estructurada (prototipo) |
| --- | --- | --- |
| Llamadas por consulta | De 3 a 5, según nuestra estimación | 1, o 2 si hay corrección |
| Quién decide el recorrido | El modelo; puede repetirse o no terminar | El código: es fijo para cada skill |
| Dependencia del proveedor | De cómo maneja las Tools cada uno | De que respete un formato JSON |

ReAct tiene sentido cuando no se sabe de antemano qué pasos hacen falta. En Blue Journey ya los conocemos: para recomendar son los cinco pasos de §4, y para cambiar la Biblioteca personal, las dos fases de §7. El modelo no decide ese recorrido: elige los discos y redacta la explicación o el resumen del cambio.

**Reglas en lugar de un SLM.** La consigna nombra un SLM rápido (un modelo de lenguaje chico) para elegir la skill, y la guía de la cátedra acepta también reglas. Elegimos reglas: con tres skills alcanzan, y Groq ya no ofrece gratis un modelo chico. Además, las reglas no cuestan nada, no suman espera y dan siempre la misma respuesta.

**Un validador en lugar del Critic.** El Critic era un segundo modelo que revisaba al primero. Duplica las llamadas, y su veredicto puede cambiar según el proveedor. Lo reemplaza un control en código que comprueba:

- que la respuesta tenga el formato pedido;
- que los discos estén entre los permitidos, sin repetirse ni pasar el máximo;
- que cada explicación de una Recomendación nombre solo músicos, discos y sellos con respaldo. Es el **control de nombres**.

Si algo falla, el modelo recibe el error y una oportunidad de corregir; si falla de nuevo, el agente se abstiene.

**El control de nombres está activado.** Antes de activarlo hicimos dos mediciones con Groq real:

| | [Primera medición](https://github.com/Nicolas725/blue-journey-utn/issues/50#issuecomment-8042247182) | [Segunda medición](https://github.com/Nicolas725/blue-journey-utn/issues/50#issuecomment-8073276090) |
| --- | --- | --- |
| Pedidos | 20 | 10, elegidos entre los difíciles |
| Abstenciones aceptadas | Hasta 1 | 0 |
| Necesitaron corrección | 3 | 0 |
| Terminaron en Abstención | 2 | 0 |
| Resultado | Quedó apagado | Quedó activado |

Las 2 Abstenciones tenían la misma causa: el modelo recibía conexiones por músico puente (§4) que el control no acepta. Dejamos de mandárselas, aunque el Oyente las sigue viendo. Esos 2 pedidos habían terminado primero en `503`, porque Groq rechazó la corrección con un `400`; los repetimos una vez y contamos la repetición.

Son pocos pedidos: alcanzan para el criterio acordado, no para asegurar que no vaya a haber Abstenciones. Tampoco miden si las explicaciones son ciertas (§11).

**Hard Stops.** Son los límites que cortan una consulta. Se pueden cambiar en `.env`.

| Límite | Valor | Qué registro deja en la auditoría |
| --- | --- | --- |
| Tiempo por consulta | 60 s | `HARD_STOP` |
| Tiempo por proveedor | 20 s | `LLM_FALLBACK` con la causa `timeout`, o `LLM_UNAVAILABLE` si era el último |
| Respuestas del modelo por consulta | 2 | `VALIDATION_FAILED` con `attempt: 2` |
| Tokens de salida por llamada | 1.500 | No tiene evento propio: se ve en los datos de la llamada (`finish_reason`) |
| Candidatos que recibe el modelo | 8 | No deja registro |

Los 20 s y 60 s reemplazan los 25 s de la Entrega 1, para dejar tiempo de pasar a otro proveedor si el primero no contesta. Si tres proveedores seguidos agotan sus 20 s, la consulta se corta antes de llegar al cuarto.

**Worst-Case Tokens: el peor caso.** Un token es un fragmento de palabra, la unidad en la que se miden el uso y los límites. El peor caso es una respuesta rechazada y su corrección, que vuelve a mandar el pedido junto con la respuesta anterior y el error:

> (P + S) + (P + R + E + S) = (6.500 + 1.500) + (6.500 + 1.500 + E + 1.500) = **17.500 tokens + E**

- **P, el pedido:** 6.500. Es el tope que controla [un test](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/tests/test_recommend_albums.py) con la selección de 5 discos más pesada, contando 3 caracteres por token. No incluye la definición del formato JSON, que viaja aparte.
- **S, la salida:** 1.500, el Hard Stop. **R, la respuesta rechazada:** como mucho, esos mismos 1.500.
- **E, el texto del error:** suele ser una frase por cada problema. No tiene un tope fijo, por eso queda aparte.

Es una estimación, no una medición, y cada cambio de proveedor puede volver a enviar el pedido. La cuenta gratuita de Groq informa un límite de 8.000 tokens por minuto. En el peor caso, la corrección no entraría en el mismo minuto: Groq la rechazaría y la atendería el siguiente proveedor. Lo deducimos de los límites; no lo vimos pasar.

Los consumos reales fueron mucho menores:

| Tokens de entrada / salida, con un disco | Groq (evidencia) | OpenRouter ([medición aparte](https://github.com/Nicolas725/blue-journey-utn/issues/57#issuecomment-8041497972)) |
| --- | --- | --- |
| Recomendación | 3.448 / hasta 264 | 3.114 / 220 |
| Alta | hasta 1.357 / 97 | 1.109 / 42 |
| Baja | hasta 1.266 / 112 | 1.088 / 37 |

## 9. Evidencia de las 4 pruebas

Cada prueba es un script que llama a los servicios reales, consulta la base para comprobar qué cambió y escribe su reporte. Las cuatro se corrieron seguidas el 25/12/2026, sobre el commit `9904274`, y quedaron `APROBADA`. Usaron los servicios reales de Groq y OpenRouter; las fallas de los proveedores se simularon. Además, la suite automática tiene 564 tests de backend y 95 de la webapp, que usan respuestas simuladas del modelo ([cierre de la corrida](https://github.com/Nicolas725/blue-journey-utn/issues/62)). Las capturas son de la webapp real, con otro Oyente que el de los scripts.

Reportes completos: [Prueba 1](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/PRUEBA_1_ZERO_BLIND_BUTTONS.md), [Prueba 2](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/PRUEBA_2_SELECCION_Y_SKILL.md), [Prueba 3](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/PRUEBA_3_FRENO_HITL_DIFF.md) y [Prueba 4](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md).

### 9.1 Prueba 1: cero Botones ciegos

El script comprueba tres cosas:

1. **Por dónde se puede escribir.** De las rutas que publica la API, solo dos no son de lectura: `POST /cowork/intent` y `POST /cowork/approve`.
2. **Con qué permisos.** `bj_api`, el rol con el que la API se conecta a la base, solo puede leer las 10 tablas de la aplicación.
3. **Qué pasa con el agente apagado.** Con una Propuesta pendiente, lo apaga de las dos formas que muestra la tabla.

Una ruta oculta no aparecería entre las que publica la API. De esas se ocupa [la suite](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/tests/test_proof_1.py): las únicas ocultas que aceptan pedidos son dos simuladores de proveedores, que existen solo en modo de demostración y no escriben datos.

| Pedido con el agente apagado | `docker compose stop mcp` | `MCP_ENABLED=false` |
| --- | --- | --- |
| Pedir Recomendaciones, agregar o quitar | `503 mcp_disabled` | `503 mcp_disabled` |
| Aprobar la Propuesta pendiente | `503 mcp_disabled` | `503 mcp_disabled` |
| Llamar a una Tool directo en el MCP | No aplica: está detenido | Rechazada |
| Agregar o quitar sin pasar por el agente (`POST` y `DELETE` en `/api/library`) | No se probó | `405` o `404`: esas rutas no existen |
| Leer el catálogo y la Biblioteca personal | `200` | `200` |
| Filas modificadas en Bibliotecas y Propuestas | 0 | 0 |

Esto contesta la API al pedir Recomendaciones con el MCP detenido:

```json
{ "detail": { "reason": "mcp_disabled",
              "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.",
              "trace_id": "4847d422-b48e-4b68-b233-3732b30903da" } }
```

<img src="img/1_agente_apagado_503.png" alt="Captura de la webapp con el agente apagado: avisa que no se puede cambiar nada" width="440">

***Captura 1.** Con el agente apagado, el pedido no se cumple y el catálogo se sigue viendo. La webapp muestra el aviso; el código `503` está en el reporte.*

### 9.2 Prueba 2: selección y carga de skills

El pedido sale con la selección, sin copiar ni pegar:

```json
{ "selected_ids": ["kind-of-blue-1959"], "current_view": "album_detail",
  "human_intent": "recomendame discos parecidos a este", "constraints": { "max_recommendations": 3 } }
```

| Pedido | Qué se cargó |
| --- | --- |
| «recomendame discos parecidos a este» | `recommend_albums` |
| Agregar los discos seleccionados | `add_to_library` |
| Quitar los discos seleccionados | `remove_from_library` |
| «hola, ¿cómo andás?» | Ninguna: `no_skill`, causa `none` |
| «recomendame y agregá a mi biblioteca» | Ninguna: `no_skill`, causa `ambiguous` |

Los MCP Resources devuelven solo las conexiones de los discos seleccionados: 37 para *Kind of Blue* y 11 para *Folk Singer*. Varias pueden llevar al mismo disco.

Una de las tres Recomendaciones del primer pedido, con una de las tres conexiones de su evidencia:

```json
{ "album_id": "a-love-supreme-1965",
  "explanation": "John Coltrane tocó el saxo tenor en Kind of Blue y luego grabó A Love Supreme como líder; ambos discos son de jazz modal (se improvisa sobre escalas, no sobre acordes que cambian rápido).",
  "evidence": [{ "connection_type": "shared_musician",
                 "evidence_path": ["kind-of-blue-1959", "john-coltrane", "a-love-supreme-1965"],
                 "detail": "John Coltrane: saxo tenor en Kind of Blue; voz y saxo tenor en A Love Supreme",
                 "source_url": "https://musicbrainz.org/release-group/77cf47ba-58cd-3f3d-a5f9-79bf89860421" }] }
```

Otra de las tres Recomendaciones, la de *Giant Steps*, tiene una frase falsa: dice que sigue la línea del jazz modal, y el Catálogo semilla lo clasifica como hard bop (§11).

<img src="img/2_seleccion_y_recomendaciones.png" alt="Captura de la webapp con la selección, el pedido y la primera Recomendación con su evidencia" width="440">

***Captura 2.** El pedido con el disco seleccionado y la primera de las tres Recomendaciones con su evidencia. El panel muestra 0/5 porque la webapp vacía la selección al entregar las Recomendaciones.*

### 9.3 Prueba 3: freno humano con diff exacto

| Paso | Respuesta | Biblioteca personal |
| --- | --- | --- |
| Pedir el alta de *A Love Supreme* | Propuesta `HITL-D9C23220`, `false` → `true` | Sin cambios: 0 filas |
| `ariel` la aprueba | `COMMITTED`, con el mismo patch de la Propuesta más la fecha | Suma 1 disco |
| `nicolas` intenta aprobar otra Propuesta de `ariel` | `403 forbidden_listener` | Sin cambios: 0 filas |
| `ariel` cancela esa Propuesta | `CANCELLED_BY_HUMAN` | Sin cambios: 0 filas |
| Pedir la baja de *A Love Supreme* y aprobarla | `COMMITTED`, con `"op": "remove"` | Resta 1 disco |
| Repetir la primera aprobación | `409 proposal_already_resolved` | Sin cambios: 0 filas |

El script también aplica el JSON Patch sobre la Biblioteca anterior y comprueba que dé exactamente la posterior.

<img src="img/3_propuesta_con_diff.png" alt="Captura de la tarjeta de aprobación con el diff y el JSON Patch desplegado" width="440">

***Captura 3.** La Propuesta espera la decisión: diff para leer y JSON Patch como detalle técnico.*

<img src="img/4_mi_biblioteca_despues_de_aprobar.png" alt="Captura de Mi Biblioteca después de aprobar, con el disco nuevo marcado" width="440">

***Captura 4.** Después de aprobar, el disco aparece en Mi Biblioteca marcado como «Nuevo».*

### 9.4 Prueba 4: trazabilidad y varios proveedores

| Situación | Qué pasó |
| --- | --- |
| Un proveedor simulado responde `429` | Contestó Groq real, con `openai/gpt-oss-20b` |
| Groq responde `429` (simulado) | Contestó OpenRouter real, con `nvidia/nemotron-3.5-super-vl:free`. La llamada al modelo tardó 4,7 s |
| No queda ningún proveedor | `503 llm_unavailable`, sin inventar una respuesta |
| El proveedor no contesta (límite bajado a 2 s para la prueba) | `503 time_limit` y evento `HARD_STOP` |
| Búsqueda de claves en los archivos y en las respuestas | Ninguna expuesta |

Un alta completa deja seis eventos con un solo `trace_id`:

| Qué pide la consigna | Evento | Qué deja anotado |
| --- | --- | --- |
| Selección humana | `INTENT_RECEIVED` | Discos seleccionados, vista y pedido |
| Skill cargada | `SKILL_LOADED` | `add_to_library`, versión 1.0.0 |
| (agregado nuestro) | `LLM_ANSWERED` | Proveedor, modelo y tokens |
| MCP Tool | `HITL_PROPOSAL_CREATED` | `propose_add_to_library`, la Propuesta y su JSON Patch |
| Aprobación HITL | `HITL_APPROVED` | Quién aprobó: `ariel` |
| Estado persistido | `MCP_TOOL_COMMITTED` | `confirm_add_to_library` y el JSON Patch aplicado |

Esta es la última línea de [`audit_trace.jsonl`](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/pruebas/audit_trace.jsonl), la del cambio aplicado:

```json
{"ts": "2026-12-25T18:51:50.484495Z", "trace_id": "d09179e7-5dc7-4718-afd0-62dc074c4369", "stage": "MCP_TOOL_COMMITTED", "listener_id": "ariel", "skill": "add_to_library", "skill_version": "1.0.0", "mcp_tool": "confirm_add_to_library", "proposal_id": "HITL-3A254002", "selected_ids": ["a-love-supreme-1965"], "reviewed_by": "ariel", "json_patch": [{"op": "add", "path": "/library/a-love-supreme-1965", "value": {"title": "A Love Supreme", "artist": "John Coltrane", "added_at": "2026-12-25T18:51:50.480996Z", "proposal_id": "HITL-3A254002"}}], "detail": {}}
```

**Cuánto tardó cada respuesta, según la auditoría:**

- Recomendaciones con Groq (2): 1,0 y 1,2 s.
- Recomendaciones con OpenRouter (1): 5,1 s, de los que 4,7 s son de la llamada al modelo.
- Propuestas con Groq (7): entre 0,6 y 0,9 s.

Son solo 10 respuestas, así que no alcanzan para medir el rendimiento.

## 10. Cómo trabajamos con la IA

Los tres usamos asistentes de programación en todo el proyecto: Claude Code (Lucas y Juan Manuel) y Antigravity (Nicolás). Seguimos un flujo de skills que separa pensar, especificar, construir y revisar. Son [las skills de Matt Pocock](https://github.com/mattpocock/skills), instrucciones para el asistente que programa; no son las tres `SKILL.md` de §6, que usa el agente de Blue Journey.

| Paso | Qué hizo la IA | Qué quedó |
| --- | --- | --- |
| Mapa (`wayfinder`) | Convirtió «hay que hacer la Entrega 2» en una lista de decisiones pendientes | [Mapa](https://github.com/Nicolas725/blue-journey-utn/issues/2) |
| Preguntas, investigación y prototipo (`grilling`, `research`, `prototype`) | Preguntó de a un tema, comparó opciones y armó tres versiones de la pantalla | [Hoja de ruta](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md), [glosario](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/GLOSSARY.md), [ADR](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/adr/0001-backend-python-por-consigna.md) y [contratos](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/contratos.md) |
| Especificación (`to-spec`) | Juntó lo decidido en un solo documento | [Spec del prototipo](https://github.com/Nicolas725/blue-journey-utn/issues/32) |
| Tickets (`to-tickets`) | La dividió en 17 partes chicas, con sus dependencias | Tickets [#33](https://github.com/Nicolas725/blue-journey-utn/issues/33) a [#49](https://github.com/Nicolas725/blue-journey-utn/issues/49) |
| Implementación (`implement-spec`, `tdd`) | Varios subagentes, en copias separadas del repo, construyeron los tickets y escribieron los tests. Al cerrar la spec pasaban 410 de backend y 89 de la webapp (después sumamos más: §9) | Rama `dev`, un merge por ticket |
| Revisión (`code-review`) | Otros agentes compararon el código con los estándares y la spec | [Cierre de la spec](https://github.com/Nicolas725/blue-journey-utn/issues/32#issuecomment-7935640074) |
| Auditoría | Cuatro agentes buscaron diferencias entre consigna, documentos y código, y un quinto verificó los 106 hallazgos: 49 repetían o completaban a otro y 3 se descartaron | [Registro de 54 discrepancias](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/entregas/entrega_2/DISCREPANCIAS.md) |

**Qué reglas seguían los agentes.** Están escritas en el repo y en la [spec de la auditoría](https://github.com/Nicolas725/blue-journey-utn/issues/58), para no repetirlas en cada pedido:

- **Un solo vocabulario:** el del glosario, en el código, los tests y los documentos.
- **Nada sin respaldo:** en la auditoría y en este informe, cada afirmación técnica tiene que apoyarse en un archivo, una decisión o la evidencia.
- **La IA no desempata:** si dos fuentes se contradicen, lo anota y recomienda; decidimos nosotros.
- **La evidencia no se edita a mano:** solo la escriben los scripts de las pruebas.

**Dónde decidimos nosotros.** La IA propuso y nosotros resolvimos. Tres decisiones que cambiaron el proyecto:

- Los cambios que pedía la auditoría no empezaron hasta que decidimos las 54 discrepancias, una por una ([decisión](https://github.com/Nicolas725/blue-journey-utn/issues/60)). No siempre aceptamos la recomendación. Por ejemplo, la IA proponía que quedarse sin saldo en un proveedor siguiera cortando la cadena, y preferimos pasar al siguiente.
- De las tres versiones de la webapp, uno de nosotros eligió la del panel lateral y pidió cinco ajustes ([decisión](https://github.com/Nicolas725/blue-journey-utn/issues/13)).
- El control de nombres quedó apagado cuando la primera medición no cumplió el criterio acordado: 2 Abstenciones en 20 pedidos, y se aceptaba 1. Elegimos qué cambiar y pedimos medir de nuevo. Con 0 en 10, se activó (§8).

**Qué aprendimos.** Un test puede pasar sin comprobar lo que dice su nombre. Lo vimos en la revisión: la Prueba 4 buscaba claves expuestas en la auditoría después de taparlas, así que no podía fallar. Desde entonces, todo control de seguridad necesita un test que plante la falla y la detecte ([estándares](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/CODING_STANDARDS.md)).

También controlamos este informe más de una vez. Lo escribió un agente, otro que no participó lo devolvió dos veces con correcciones, y después lo revisamos sección por sección, con ayuda de un agente. En esa última revisión todavía apareció una cita equivocada de `audit_trace.jsonl`, ya corregida.

## 11. Limitaciones y líneas futuras

**Lo que el prototipo no garantiza**

- **El texto de las explicaciones.** El control de nombres revisa a quién se nombra, no lo que se dice: no ve una frase falsa armada con nombres permitidos.
  - **En la segunda medición (10 pedidos, §8):** una explicación ubicó a *Giant Steps* en el jazz modal, otra puso a Elvin Jones en *Maiden Voyage* y otra llamó hard bop a *A Love Supreme*.
  - **En la evidencia de la corrida final:** la Prueba 2 repite el error de *Giant Steps*. La Prueba 4 dice que sus sesiones fueron en mayo de 1959, cuando la fuente habla solo de las principales.
  - **Otras fallas:** a veces queda sin explicar un término técnico a un principiante, o aparece una descripción del sonido sin respaldo.
- **La identidad.** El Selector de Oyente es una lista de cuatro nombres, sin contraseña. Por eso, un programa de la misma computadora podría escribir hablándole directo al MCP, y la auditoría lo anotaría como aprobado. Lo dedujimos del código; no lo probamos.
- **La separación de credenciales.** El contenedor de la API recibe también la credencial de administración que usa el script de instalación, aunque la API no la usa. La separación de permisos protege de un error de la API, no de un código que lea esa credencial.
- **Una aprobación sin respuesta.** Si el MCP no responde a una aprobación, el Oyente no sabe si el cambio se guardó y tiene que volver a decidir; nunca se aplica dos veces (§7).
- **Las Propuestas sin decidir.** Una Propuesta que nadie aprueba ni cancela queda pendiente y no vence. Si la Biblioteca personal cambió y el cambio ya no se puede aplicar, aprobarla da `409` y no escribe nada. Falta definir si debe vencer ([pendiente](https://github.com/Nicolas725/blue-journey-utn/issues/77)).
- **Algunas fuentes.** El detalle está en los [contratos §1](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/contratos/modelo-y-oyentes.md#fuentes-de-los-datos-del-catálogo-semilla) y, para el año y el título, en el [registro de discrepancias](https://github.com/Nicolas725/blue-journey-utn/blob/entrega-2/docs/entregas/entrega_2/DISCREPANCIAS.md) (D-34). Esto es lo que no garantizan:

| Dato | De dónde sale | Qué no garantiza |
| --- | --- | --- |
| Relaciones entre discos (20) | Wikipedia (19) y Guitar Player (1) | En dos, *Midnight Blue* → *Folk Singer* e *Idle Moments* → *A Love Supreme*, la fuente conecta a los artistas y no a los discos. La explicación guardada en el catálogo dice solo eso |
| Resúmenes de los discos | Un agente de IA, a partir de Wikipedia en inglés | El enlace de la ficha, a MusicBrainz, respalda los datos del disco y no el resumen |
| Estilos | Clasificación nuestra | El enlace lleva al disco, no prueba el estilo |
| Año y título | La lista de 20 discos que definimos | En cuatro, MusicBrainz da otro año: *Blue Train*, *Speak No Evil*, *Idle Moments* e *I Left My Blues in San Francisco*. En el último también cambia el título |

**Lo que no comprobamos**

- Hugging Face y Ollama no se probaron ([pendiente](https://github.com/Nicolas725/blue-journey-utn/issues/53)). No sabemos si respetan el formato pedido ni cuánto tardan. Sin GPU, Ollama puede no llegar a contestar en los 20 s que tiene cada proveedor.
- La falta de saldo (`402`) y una corrección contestada por OpenRouter se probaron solo con respuestas simuladas.
- En la primera medición, Groq rechazó dos correcciones con un `400`. Como no volvió a pasar, no sabemos la causa, ni vimos con el servicio real el cambio de proveedor previsto para ese caso.
- Durante la corrida, Groq informó una cuota gratuita de 100 pedidos por día y 8.000 tokens por minuto. Medimos dejando un minuto entre llamadas, así que no sabemos cómo responde con uso seguido.

**Líneas futuras, no construidas**

- **Un login.** Reemplazaría al Selector de Oyente. Para cerrar también el acceso directo, el MCP tendría que comprobar quién lo llama.
- **Un modelo chico propio.** Con más skills, un SLM podría reemplazar las reglas del router. Se podría ajustar con LoRA, una técnica que entrena solo una parte pequeña del modelo con ejemplos propios.
- **Caracterizar la música a escala.** Para recomendar por clima o por sonido en un catálogo grande, analizaríamos el audio de discos que digitalizáramos nosotros, siempre que tuviéramos derecho a usarlos así. Los datos obtenidos se guardarían en tablas, por disco y con el método usado, para poder citarlos como evidencia. Hay herramientas para probar: [Essentia](https://essentia.upf.edu/licensing_information.html) (licencia AGPLv3, con modelos CC BY-NC-SA 4.0, de uso no comercial) y [CLAP para música](https://huggingface.co/laion/larger_clap_music) (Apache-2.0), licencias consultadas el 25/12/2026. El límite sería conseguir audio con permiso, no el modelo.
