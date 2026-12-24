# Proveedores LLM compatibles con OpenAI: gratis o baratos, con tools

> **Nota (24/12/2026):** esta investigación es del 10/12/2026 y se conserva como se escribió. Algunas de sus recomendaciones no se siguieron. Lo vigente está en los [ADR](../adr/) y los [contratos](../contratos.md).

> **Pregunta (ticket B de la hoja de ruta):** ¿qué proveedores compatibles con OpenAI podemos usar gratis o muy barato (Groq, OpenRouter, Hugging Face, Ollama en CPU y otros), con qué modelos que llamen tools de forma confiable, con qué `base_url`, autenticación, límites y comportamiento ante rate limit? ¿Qué SLM corre bien en CPU con tools? ¿Cómo simulamos un `429` en la demo?
>
> **Fecha de consulta de todas las fuentes:** 2026-12-10. Precios, límites y catálogos cambian seguido: antes de la entrega, volver a mirar las páginas de "Fuentes". Lo que no se pudo confirmar está marcado con **(no verificado)**.

## 1. Resumen rápido

- **Groq** es la mejor opción gratuita para el agente: API compatible con OpenAI, muy rápido, todos sus modelos soportan tools y devuelve `429` con `retry-after` y headers `x-ratelimit-*`. Ojo: **`llama-3.1-8b-instant` y `llama-3.3-70b-versatile` se dieron de baja para free/developer el 2026-08-16**. Hay que usar `openai/gpt-oss-20b`, `openai/gpt-oss-120b` o `qwen/qwen3.8-27b`. [G-dep]
- **OpenRouter** tiene modelos `:free` con tools y un router `openrouter/free`, pero con límites chicos: 20 RPM y **50 RPD** si nunca se cargaron créditos; 1000 RPD con 10 USD o más cargados alguna vez. [OR-lim]
- **Hugging Face Inference Providers** hoy **no da créditos gratis a cuentas free** (solo PRO/Team: 2 USD/mes). Es pago por uso, aunque muy barato: `gpt-oss-20b` cuesta desde 0,03 USD/M tokens de entrada. [HF-price] [HF-models]
- **Ollama local** es gratis y funciona sin internet. Con CPU y 16 GB de RAM conviene usar modelos de 1,7B a 4B con tools (`qwen3:4b`, `qwen3.5:4b`, `granite4:3b`, `llama3.2:3b`, `lfm3:1.7b`). No soporta `tool_choice` y su contexto por defecto es de 4k. [OL-compat] [OL-ctx]
- **El SDK `openai` reintenta solo** los `429`, timeouts y `5xx` (2 veces por defecto), y su timeout por defecto es de 10 minutos. En nuestro router hay que poner `max_retries=0` y un `timeout` corto para que la `FALLBACK_CHAIN` rote enseguida. [OAI-py]

## 2. Tabla comparativa

| Proveedor | `base_url` | Auth | Modelos con tools recomendados | Contexto | Límites free | Señal de rate limit |
|---|---|---|---|---|---|---|
| **Groq** | `https://api.groq.com/openai/v1` [G-oai] | `GROQ_API_KEY` (Bearer) | `openai/gpt-oss-20b`, `openai/gpt-oss-120b`, `qwen/qwen3.8-27b` (preview) [G-tools] | 131.072 en los tres [G-models] | 30 RPM · 1K RPD · 8K TPM · 200K TPD por modelo (ver nota) [G-rl] | `429` + `retry-after` (segundos); `x-ratelimit-{limit,remaining,reset}-{requests,tokens}` en todas las respuestas [G-rl] |
| **OpenRouter** | `https://openrouter.ai/api/v1` [OR-api] | `OPENROUTER_API_KEY` (Bearer); headers opcionales `HTTP-Referer` y `X-OpenRouter-Title` / `X-Title` | `google/gemma-4-31b-it:free`, `google/gemma-4-26b-a4b-it:free`, `nvidia/nemotron-3.5-lightning:free`, `openrouter/free` [OR-models] | 262K (Gemma 4); 1M (Nemotron Lightning); 200K (`openrouter/free`) | 20 RPM; 50 RPD (<10 USD cargados) o 1000 RPD (≥10 USD) [OR-lim] | `429` con `error_type: rate_limit_exceeded` + headers `X-RateLimit-*`; `402` si el saldo es negativo, aun en modelos free [OR-lim] |
| **Hugging Face** | `https://router.huggingface.co/v1` [HF-idx] | `HF_TOKEN` fine-grained con permiso "Make calls to Inference Providers" | `openai/gpt-oss-20b` (0,03/0,13–0,15 USD/M), `openai/gpt-oss-120b` (0,03–0,05/0,15–0,25), `meta-llama/Llama-3.1-8B-Instruct:groq` (0,05/0,08) [HF-models] | 131K | **Sin créditos gratis para free**; PRO/Team 2 USD/mes [HF-price] | Si un proveedor está caído o con rate limit, el router cambia de proveedor solo [HF-idx]. Código de error al quedarse sin créditos: **(no verificado)** |
| **Ollama local** | `http://localhost:11434/v1/` [OL-compat] | `api_key="ollama"` (obligatorio en el SDK, pero se ignora) | `qwen3:4b`, `qwen3.5:4b`, `granite4:3b`, `llama3.2:3b`, `lfm3:1.7b` (ver §4) | Por defecto 4k con <24 GiB de VRAM; se cambia con `OLLAMA_CONTEXT_LENGTH` [OL-ctx] | Sin límite: depende del hardware | No hay `429`. Lo que falla es la conexión (`APIConnectionError`) si `ollama serve` está apagado, o un timeout si la CPU no da abasto |
| *Cerebras (opcional)* | **(no verificado)**; consultar su doc de compatibilidad con OpenAI | `CEREBRAS_API_KEY` | `gpt-oss-120b`, `qwen-3.8-27b` [CB-rl] | **(no verificado)** | Free Trial con 5 USD: `gpt-oss-120b` 5 RPM / 1M TPD; `qwen-3.8-27b` 300 RPM sin tope diario [CB-rl] | `429 Too Many Requests` [CB-rl] |
| *Google AI Studio (opcional)* | `https://generativelanguage.googleapis.com/v1beta/openai/` [GM-oai] | `GEMINI_API_KEY` | Soporta `tools` y `tool_choice` en la capa OpenAI [GM-oai] | **(no verificado)** | La tabla free consultada no muestra los modelos de texto Gemini **(no verificado)** [GM-rl] | **(no verificado)** |

**Nota sobre los límites de Groq.** La página de rate limits dice que la tabla muestra "the base limits for the Developer plan", pero los valores (30 RPM / 1K RPD / 8K TPM) coinciden con lo que la comunidad reporta para el plan Free. La cifra autoritativa de cada cuenta está en `console.groq.com/settings/limits`, así que conviene revisarla con la cuenta del equipo. Los límites son **por organización**, no por usuario, y los tokens cacheados no cuentan. [G-rl]

**Advertencias por proveedor:**

- **Groq:** no acepta `logprobs`, `logit_bias`, `top_logprobs` ni `messages[].name`, y devuelve `400` si se mandan. `n` tiene que valer 1. [G-oai] Los modelos `gpt-oss` **no hacen llamadas a tools en paralelo**; `qwen3.8-27b` sí. [G-tools] Los modelos *preview* (como `qwen3.8-27b`) "may be discontinued at short notice". [G-models]
- **OpenRouter:** puede devolver **`200` con un objeto `error` en el body** y sin `choices`. Pasa cuando la falla ocurre después de que el proveedor aceptó el request. El router tiene que revisar `error` aunque el status sea 200. [OR-err] El parámetro `models: [...]` hace fallback del lado de OpenRouter, también ante rate limit. Si un modelo free cae en uno pago, se cobra el pago, así que para que siga siendo gratis hay que listar solo modelos `:free`. [OR-fb] Sobre si los proveedores free registran o entrenan con los prompts, la doc consultada no dice nada **(no verificado)**. [OR-free]
- **Hugging Face:** el routing interno ahora lo hace OpenRouter. [HF-idx] El modelo se fija con un sufijo: `:cheapest`, `:fastest` o el nombre del proveedor, por ejemplo `openai/gpt-oss-20b:cheapest`. [HF-idx]

## 3. Costo estimado si pagamos

Precios por millón de tokens de entrada/salida, según `router.huggingface.co/v1/models` y `openrouter.ai/api/v1/models` el 2026-12-10 [HF-models] [OR-models]:

- `openai/gpt-oss-20b`: 0,03 / 0,13 USD (OpenRouter y HF/coreweave).
- `meta-llama/llama-3.1-8b-instruct`: 0,05 / 0,08 USD (OpenRouter; HF vía Groq).
- `openai/gpt-oss-120b`: 0,03–0,05 / 0,15–0,25 USD (HF, según el proveedor).

Ejemplo: una demo con 300 llamadas de unos 4K tokens de entrada y 500 de salida suma 1,2M de entrada y 0,15M de salida. Con `gpt-oss-20b` cuesta **menos de 0,06 USD**. Cargar 10 USD en OpenRouter alcanza de sobra y además sube el límite free a 1000 RPD.

## 4. Ollama en CPU (laptop de 16 GB, sin GPU)

Modelos locales con la etiqueta `tools` en ollama.com (tamaño de descarga en Q4):

| Modelo | Tamaño | Contexto máx. | Uso sugerido |
|---|---|---|---|
| `lfm3:1.7b` | 1,1–1,7 GB | 256K | Router o clasificador liviano. Pensado "for local agents, tool calling, structured outputs" [OL-lfm3] |
| `qwen3:1.7b` | 1,4 GB | 40K | Router liviano. Tiene modo *thinking* que conviene apagar [OL-qwen3] |
| `granite4:3b` | 2,1 GB | 128K | Fallback local. Anuncia "function-calling tasks" [OL-granite4] |
| `llama3.2:3b` | 2,0 GB | 128K | Fallback local clásico [OL-llama32] |
| `qwen3:4b` | 2,5 GB | 256K | **Mejor candidato a fallback local con tools** [OL-qwen3] |
| `qwen3.5:4b` | 3,3–4,0 GB | 256K | Alternativa más nueva (también multimodal) [OL-qwen35] |
| `qwen3:8b` / `qwen3.5:9b` | 5,2 / 6,6–7,6 GB | 40K / 256K | Entra en 16 GB, pero en CPU va a ser lento para loops de tools |

Puntos clave:

- **El contexto por defecto es de 4k tokens** con <24 GiB de VRAM. [OL-ctx] Entre el system prompt, el JSON schema de las 7 tools MCP y los Resources leídos se superan 4k enseguida. Hay que levantar el servidor con `OLLAMA_CONTEXT_LENGTH=16384 ollama serve`, o crear un `Modelfile` con `PARAMETER num_ctx 16384`, porque la API OpenAI no permite fijar el contexto por request. [OL-ctx] [OL-compat] Más contexto ocupa más RAM y vuelve más lento el procesamiento del prompt en CPU.
- **`tool_choice` no está soportado** en `/v1/chat/completions` de Ollama, y tampoco `n`, `logprobs` ni `logit_bias`. [OL-compat] El router no puede usar `tool_choice` para forzar una tool en ese proveedor: hay que inyectarlo solo para Groq, OpenRouter y HF, o no usarlo nunca.
- **Modo thinking:** para modelos con razonamiento, Ollama acepta `reasoning_effort`. [OL-compat] En CPU conviene apagarlo o bajarlo, porque cada token de razonamiento cuesta tiempo.
- **Velocidad:** no hay cifra oficial de tokens/s en CPU. Hay que medirla en cada laptop (`ollama run qwen3:4b --verbose` muestra *eval rate*) y anotarla en el informe **(no verificado)**. Como referencia sin fuente primaria, un modelo de 3–4B en Q4 suele rondar entre unos pocos y ~15 tokens/s en CPU moderna. Es aceptable para routing y explicaciones cortas, pero lento para varias rondas de tools.
- **Ollama Cloud** (`https://ollama.com/v1` + `OLLAMA_API_KEY`) **no es gratis**: es pago por uso con 3 requests concurrentes. [OL-compat] [OL-price]

## 5. Comportamiento del SDK `openai` (Python) que afecta a la `FALLBACK_CHAIN`

Según el README de `openai-python` [OAI-py]:

- Se reintentan solos los errores 408, 409, **429** y ≥500, además de los de conexión: **2 veces por defecto**, con backoff. `max_retries=0` desactiva esos reintentos.
- El **timeout por defecto es de 10 minutos**. Un timeout lanza `APITimeoutError`, que también se reintenta 2 veces.
- Mapeo de errores: `429 → RateLimitError`, `≥500 → InternalServerError`, sin respuesta → `APIConnectionError`. `APITimeoutError` es una subclase de `APIConnectionError`.
- La versión actual del SDK usa **HTTPX2** por defecto. Un `http_client` propio tiene que ser `DefaultHttpx2Client` (ver `httpx2.md` en el repo). Para mockear, es más robusto un servidor HTTP falso que un transport, porque no depende de la versión del SDK.

Regla para `llm_router.py`:

1. Crear el cliente de cada proveedor con `max_retries=0` y un `timeout` de 20–30 s; Ollama en CPU necesita más, unos 60–90 s.
2. Ante `RateLimitError`, `APITimeoutError`, `APIConnectionError` o `InternalServerError` (y, en OpenRouter, ante un `200` con `error` en el body), registrar el evento en `audit_trace.jsonl` y pasar al siguiente proveedor.
3. Ante `400`, `401` o `402`, no rotar a ciegas: es un error de configuración o de saldo. Loguearlo y cortar, o rotar dejando la marca `config_error`.

## 6. Cómo simular un `429` de forma determinística para la demo

Opción recomendada: **un proveedor falso dentro de la cadena**. Es determinística, no gasta cuota real, pasa por el camino HTTP real del SDK y queda visible en el log.

- Agregar un endpoint de prueba en el backend FastAPI, solo cuando `DEMO_MODE=1`. Por ejemplo, `POST /mock-llm/v1/chat/completions`, que siempre responda `429` con header `retry-after: 30` y body `{"error":{"message":"simulated rate limit","type":"rate_limit_exceeded"}}`.
- Declararlo como proveedor `mock429` con `MOCK429_BASE_URL=http://127.0.0.1:8000/mock-llm/v1` y ponerlo **primero** en la cadena de la demo: `FALLBACK_CHAIN=mock429,groq,openrouter,huggingface,ollama`.
- El SDK lanza un `RateLimitError` real (con `max_retries=0`), el router rota a `groq` y `audit_trace.jsonl` muestra `provider=mock429 status=429 → provider=groq status=200`. Esa es la evidencia para `PRUEBA_4`.
- Variante para **timeout**: otro endpoint que haga `sleep` más largo que el `timeout` del cliente, o apuntar a un puerto cerrado para provocar `APIConnectionError`. Apagar `ollama serve` también sirve como caso "proveedor caído".

Alternativa más simple: una variable `FORCE_FAIL_PROVIDER=groq` que haga que el router lance `RateLimitError` antes de llamar. Es menos realista porque no pasa por HTTP. Provocar un 429 real saturando Groq (más de 30 RPM) no es determinístico y consume cuota: no conviene.

## 7. `.env.example` sugerido

```dotenv
# --- Motor LLM unificado (SDK openai) ---
LLM_PROVIDER=groq
FALLBACK_CHAIN=groq,openrouter,huggingface,ollama
# Demo de failover (Prueba 4): FALLBACK_CHAIN=mock429,groq,openrouter,huggingface,ollama
LLM_TIMEOUT_SECONDS=25
LLM_MAX_RETRIES=0

# Groq
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_API_KEY=...
GROQ_MODEL=openai/gpt-oss-20b

# OpenRouter (solo modelos :free para mantener costo 0)
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_API_KEY=...
OPENROUTER_MODEL=google/gemma-4-31b-it:free

# Hugging Face Inference Providers (requiere créditos o PRO)
HF_BASE_URL=https://router.huggingface.co/v1
HF_TOKEN=...
HF_MODEL=openai/gpt-oss-20b:cheapest

# Ollama local (la key la exige el SDK, pero Ollama la ignora)
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_API_KEY=ollama
OLLAMA_MODEL=qwen3:4b
OLLAMA_TIMEOUT_SECONDS=90
# Router SLM liviano (opcional)
ROUTER_MODEL=lfm3:1.7b

# Mock para simular 429 (solo demo)
DEMO_MODE=0
MOCK429_BASE_URL=http://127.0.0.1:8000/mock-llm/v1
MOCK429_API_KEY=mock
MOCK429_MODEL=mock
```

`.env` va en `.gitignore`. `.env.example` tiene solo placeholders (`...`) y ningún valor real.

## 8. Recomendación para Blue Journey

1. **Proveedor principal: Groq con `openai/gpt-oss-20b`.** Es gratis y rápido, tiene tools nativas, contexto de 131K y headers de rate limit claros. Para razonamiento más pesado (Critic, síntesis) se puede usar `openai/gpt-oss-120b` con los mismos límites. `qwen/qwen3.8-27b` queda como opción si necesitamos tools en paralelo, sabiendo que es *preview*. **No usar `llama-3.1-8b-instant` ni `llama-3.3-70b-versatile`**: están dados de baja para free/developer desde el 2026-08-16. [G-dep]
2. **Orden de `FALLBACK_CHAIN`: `groq → openrouter → huggingface → ollama`.**
   - **OpenRouter** con un `:free` que tenga tools (`google/gemma-4-31b-it:free`) es el primer respaldo gratuito. Si el equipo carga 10 USD una sola vez, el límite pasa de 50 a 1000 RPD, que es lo que conviene para no quedarnos sin cupo en los ensayos.
   - **Hugging Face** cumple el requisito de la consigna, pero cuesta centavos (sin créditos free). Hay que decidir si alguien carga saldo; si no, queda en el `.env.example` y se demuestra configurado pero sin uso.
   - **Ollama** va último en la cadena del agente porque en CPU es lento para loops de tools, pero es el único que nunca da `429` y funciona offline.
   - La consigna de ejemplo pone Ollama primero (`ollama,groq,openrouter,huggingface`). Es válido si alguien tiene GPU; en nuestras laptops conviene invertirlo y justificarlo en el informe.
3. **Opción local:** `qwen3:4b` como fallback del agente, con `OLLAMA_CONTEXT_LENGTH=16384` y el thinking apagado. `lfm3:1.7b` o `qwen3:1.7b` como **router SLM liviano** para clasificar intención y extraer JSON, a temperatura 0, sin depender de `tool_choice`.
4. **Explicaciones cortas en español** para las recomendaciones de discos: cualquier modelo de la cadena alcanza; con `gpt-oss-20b` en Groq va a ser casi instantáneo.
5. **Para la demo de Prueba 4:** usar el proveedor `mock429` primero en la cadena (§6), con `max_retries=0` y la rotación registrada en `audit_trace.jsonl`.

## 9. Abierto / no verificado

- **Límites del plan Free de Groq:** la doc oficial rotula la tabla como "Developer plan base limits". Confirmar en `console.groq.com/settings/limits` con la cuenta del equipo.
- **Precio propio de Groq:** `groq.com/pricing` no mostraba precios por token el día de la consulta. Los precios citados salen de los listados de HF y OpenRouter.
- **Hugging Face:** qué status devuelve el router al quedarse sin créditos (probablemente `402`) y si expone headers de rate limit. No figura en las páginas consultadas.
- **OpenRouter:** política de logging o entrenamiento de los proveedores de modelos `:free`, y la confiabilidad real de tool calling de cada modelo `:free`. La API declara `tools` en `supported_parameters`, pero no lo probamos.
- **Ollama en CPU:** tokens/s reales de cada modelo en nuestras laptops, y qué tan bien `qwen3:4b` o `granite4:3b` respetan el schema de nuestras 7 tools. Hay que medirlo con un script de prueba.
- **Cerebras y Google AI Studio:** `base_url` de Cerebras, contexto en free trial y límites free de los modelos de texto Gemini no confirmados. Quedan como opcionales.
- **Contradicción en Groq:** `docs/models` sigue listando `llama-3.1-8b-instant` y `llama-3.3-70b-versatile` como *production*, mientras que `docs/deprecations` los da de baja para free/developer. Vale lo de deprecations.

## Fuentes (consultadas el 2026-12-10)

- [G-rl] Groq, Rate limits: https://console.groq.com/docs/rate-limits
- [G-models] Groq, Models: https://console.groq.com/docs/models
- [G-tools] Groq, Tool use: https://console.groq.com/docs/tool-use
- [G-oai] Groq, OpenAI compatibility: https://console.groq.com/docs/openai
- [G-dep] Groq, Deprecations: https://console.groq.com/docs/deprecations
- Groq, ficha de `llama-3.1-8b-instant`: https://console.groq.com/docs/model/llama-3.1-8b-instant
- [OR-lim] OpenRouter, Limits: https://openrouter.ai/docs/api-reference/limits
- [OR-api] OpenRouter, API overview: https://openrouter.ai/docs/api-reference/overview
- [OR-err] OpenRouter, Errors: https://openrouter.ai/docs/api-reference/errors
- [OR-fb] OpenRouter, Model fallbacks: https://openrouter.ai/docs/guides/routing/model-fallbacks
- [OR-free] OpenRouter, Free router: https://openrouter.ai/docs/guides/routing/routers/free-router
- [OR-models] OpenRouter, listado público de modelos (JSON): https://openrouter.ai/api/v1/models
- [HF-idx] Hugging Face, Inference Providers: https://huggingface.co/docs/inference-providers/index
- [HF-price] Hugging Face, Pricing and Billing: https://huggingface.co/docs/inference-providers/pricing
- [HF-models] Hugging Face router, listado de modelos (JSON): https://router.huggingface.co/v1/models
- [OL-compat] Ollama, OpenAI compatibility: https://docs.ollama.com/api/openai-compatibility
- [OL-ctx] Ollama, Context length: https://docs.ollama.com/context-length
- [OL-price] Ollama, Pricing: https://ollama.com/pricing
- [OL-qwen3] https://ollama.com/library/qwen3 · [OL-qwen35] https://ollama.com/library/qwen3.5 · [OL-llama32] https://ollama.com/library/llama3.2 · [OL-granite4] https://ollama.com/library/granite4 · [OL-lfm3] https://ollama.com/library/lfm3 · búsqueda por capacidad `tools`: https://ollama.com/search?c=tools
- [OAI-py] openai-python README (retries, timeouts, errores, http_client): https://github.com/openai/openai-python/blob/main/README.md
- [CB-rl] Cerebras, Rate limits: https://inference-docs.cerebras.ai/support/rate-limits
- [GM-oai] Google AI Studio, OpenAI compatibility: https://aistudio.google.com/docs/openai
- [GM-rl] Google AI Studio, Rate limits: https://aistudio.google.com/docs/rate-limits
