# Contratos — Skills, router y MCP Resources

> [← Índice de contratos](../contratos.md)

## 11. Skills, router y MCP Resources

Resuelve [Definir las 2 SKILL.md y el AGENT_BOOTSTRAP.md](https://github.com/Nicolas725/blue-journey-utn/issues/12). Las skills viven en [`skills/<name>/SKILL.md`](../../skills/), todas en inglés y con `enabled: true`:

| Skill | Resources | Tools | `requires_hitl` | T | Salida |
|---|---|---|---|---|---|
| `recommend_albums` | `album`, `album/{id}/candidates`, `library` | — | no | 0.3 | `RecommendOutput` |
| `add_to_library` | `album`, `library` | `propose_add_to_library`, `confirm_add_to_library`, `cancel_proposal` | sí | 0 | `AddToLibraryOutput` |
| `remove_from_library` | `album`, `library` | `propose_remove_from_library`, `confirm_remove_from_library`, `cancel_proposal` | sí | 0 | `RemoveFromLibraryOutput` |

`log_event` no figura en ninguna skill: es una Tool de infraestructura que usa FastAPI, no el agente.

### Frontmatter

`name`, `version` (semver; va a la auditoría como `skill_version`), `enabled`, `description`, `triggers: {views, keywords}`, `allowed_mcp_resources`, `allowed_mcp_tools`, `requires_hitl`, `temperature` y `output_model`.

- **`description`** es documentación para humanos y para el informe. El router **no** la lee. En Claude Code la `description` sirve para que un LLM elija la skill; acá el router es por reglas ([ADR 0003](../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md)), para no gastar una llamada LLM por vuelta y para que la Prueba 2 sea reproducible con cualquier proveedor. Si algún día el router pasa a ser un SLM (línea futura), puede usar `description` sin cambiar el formato.
- **`allowed_mcp_tools`** se controla en el código antes de cada Tool que modifica datos ([§6](aprobacion-y-patch.md#6-post-coworkapprove)). **`allowed_mcp_resources`** y **`requires_hitl`** documentan lo que el grafo ya hace: qué Resources lee para esa skill, y que toda Tool `propose_*` termina en `human_gate`. Cambiarlos en la `SKILL.md` no cambia el grafo.
- **El cuerpo** (todo lo que va después del frontmatter) es el prompt de sistema de la vuelta, con secciones fijas: *When to use*, *Preconditions*, *What you receive*, *Rules*, *Validation criteria* y *Example*. Lo que leen los humanos es lo mismo que lee el modelo.
- **Los Hard Stops** (2 llamadas, 20 s por proveedor, 60 s por vuelta, 1.500 tokens, 8 candidatos) son globales y viven en `.env`, no en cada skill.

### Router

1. FastAPI lee los frontmatters de todas las skills con `enabled: true` al arrancar. El cuerpo se carga recién cuando el router elige la skill.
2. `current_view` filtra las skills elegibles: las que tienen esa vista en `triggers.views`. Ninguna vista elige una skill por sí sola.
3. Se normaliza `human_intent` a minúsculas y sin tildes (`ñ` → `n`). Una palabra clave coincide si es el **comienzo de una palabra** del texto, o de una secuencia de palabras si tiene espacios. Por eso `sum` coincide con «sumá» pero no con «resumen».
4. Si coincide exactamente una skill elegible, se carga. Si no coincide ninguna, la respuesta es `no_skill` con `cause: none`; si coinciden dos o más, `no_skill` con `cause: ambiguous`.

| Vista | Skills elegibles |
|---|---|
| `catalog` | `recommend_albums`, `add_to_library` |
| `album_detail` | las tres |
| `personal_library` | `recommend_albums`, `remove_from_library` |
| `recommendations` | `recommend_albums`, `add_to_library` |

Las palabras clave están solo en español. Para la Entrega 2, todo lo que lee el Oyente va en español rioplatense; la UI en inglés queda fuera de alcance.

### Resource `bluejourney://album/{album_id}/candidates`

Devuelve los candidatos de la consulta KAG de 1 o 2 saltos **para un solo álbum**, con la forma `{album_id, hop, connection_type, evidence_path, detail, source_url}`: una fila por camino, así que un mismo candidato puede aparecer más de una vez si se conecta por caminos distintos. El Resource no conoce al Oyente: no filtra ni corta. Así el agente recibe el contexto a través de MCP Resources filtrados por `selected_ids`, como pide la Prueba 2, y no con un SQL directo desde FastAPI.

| `connection_type` | `hop` | `evidence_path` | `detail` |
|---|---|---|---|
| `documentary_relation` | 1 | `[seleccionado, candidato]`, aunque el Catálogo guarde la relación al revés | `album_relations.documentary_explanation` |
| `shared_musician` | 1 | `[seleccionado, músico, candidato]` | el músico y qué toca en cada disco |
| `same_style` | 1 | `[seleccionado, estilo, candidato]` | el nombre del estilo |
| `same_label` | 1 | `[seleccionado, sello, candidato]` (el sello no tiene id: va su nombre) | el nombre del sello |
| `bridge_musician` | 2 | `[seleccionado, músico, disco intermedio, músico puente, candidato]` | qué dos músicos hacen el puente, y en qué discos |

- **`detail`** es el camino en palabras, en español. Sin él, ni el modelo ni el Oyente tendrían el nombre del músico o la explicación documental: `evidence_path` solo lleva ids.
- **`source_url`** es el de la relación en `documentary_relation`, y el del candidato en las demás. En `same_style`, el enlace lleva al disco y no respalda el estilo: los estilos son una clasificación de Blue Journey ([§1](modelo-y-oyentes.md#fuentes-de-los-datos-del-catálogo-semilla)).
- **La producción no cuenta.** Los créditos con `role = 'producer'` no forman caminos `shared_musician` ni `bridge_musician`: compartir productor no es una conexión musical. Alfred Lion produjo 8 discos de Blue Note y repetiría lo que ya dice `same_label`. Quien además toca en el disco sí cuenta.
- **2 saltos.** Solo es `bridge_musician` si ninguno de los dos músicos está en las dos puntas: si lo está, ese vínculo ya es de 1 salto.
- **Orden:** por `hop` y, dentro de 1 salto, en el orden de la tabla: de la conexión más fuerte a la más débil. Después, por `album_id` y `evidence_path`.

### Cómo se arma la lista de candidatos que recibe el LLM

El código del grafo lee el Resource de **cada** álbum de `selected_ids` y la Biblioteca personal (`bluejourney://library/{listener_id}`), y arma la lista así:

1. **Saca** los candidatos que están en `selected_ids` o en la Biblioteca personal del Oyente.
2. **Agrupa por `album_id`.** Cada candidato queda como `{album_id, hop, matches, evidence}`:
   - `hop` es el menor salto entre sus caminos;
   - `matches` es la cantidad de álbumes seleccionados con los que conecta;
   - `evidence` es la lista de sus caminos `{connection_type, evidence_path, detail, source_url}`, con la misma forma que `evidence` en la respuesta `recommendations` ([§4](cowork-y-llm.md#4-post-coworkintent)). Va un camino de cada álbum seleccionado por turno, y dentro de cada uno, en el orden del Resource.
3. **Ordena:** primero los de mayor `matches`; después, los de menor `hop`.
4. **Corta en 8** (el Hard Stop de candidatos). Los que conectan con más de un álbum seleccionado entran primero. Los demás lugares se reparten **intercalando los álbumes seleccionados**: uno de cada álbum por turno, en el orden de `selected_ids`, y dentro de cada álbum por menor `hop`.
5. Si la lista queda vacía, la respuesta es la Abstención `no_candidates`, sin llamar al LLM.

A igual `matches` y `hop` se mantiene el orden de lectura: el de `selected_ids` y, dentro de cada álbum, el del Resource. Si un álbum seleccionado se queda sin candidatos, los demás completan los lugares. Por eso el mismo pedido sobre el mismo estado arma siempre la misma lista.

**Lo que lee el modelo es más corto.** De cada candidato recibe solo los 3 primeros caminos (o uno por álbum seleccionado, si conecta con más de 3) y sin `source_url`. Antes se sacan los `bridge_musician` de un álbum seleccionado que también tiene una conexión directa: son los mismos que no acepta el control de nombres ([§5](cowork-y-llm.md#5-salida-estructurada-del-llm)). Con todos, una selección de 5 álbumes pasa los 8.000 tokens por minuto del plan gratuito de Groq, que cuenta también los 1.500 de salida. La respuesta al Oyente lleva la `evidence` completa.

Ejemplos (con candidatos ilustrativos):

- **Kind of Blue + Blue Train:** A Love Supreme y Somethin' Else conectan con los dos (`matches: 2`) y quedan primeros. Su `evidence` trae los dos caminos, así el LLM puede explicar que conectan con los dos discos elegidos.
- **Kind of Blue + Folk Singer, con 6 candidatos cada uno y ninguno en común:** quedan 4 de jazz y 4 de blues, no 6 y 2.
