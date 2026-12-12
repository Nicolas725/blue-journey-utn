# MANUAL OFICIAL DEL APARATO MULTICANAL HITL, ARQUITECTURA LORA/QLORA Y AGENDA SEMÁNTICA PGVECTOR
**Cátedra de Inteligencia Artificial Agéntica 2026 | Docente Investigador: Garcia Traba, Ariel H.**  
*Estándar Pedagógico 2030: Agent-First, Consentimiento Informado (HITL), CPUID Agéntico y Soberanía Tecnológica.*

---

## 1. Filosofía Pedagógica y Arquitectónica 2030

El presente desarrollo rompe de manera definitiva con el modelo anacrónico de la informática clásica donde el humano actúa como un mecanógrafo pasivo escribiendo código imperativo mientras un motor de cómputo ciego procesa instrucciones sin criterio.

En la visión de Ariel García Traba para el período 2026–2030, se consolidan cuatro pilares constitutivos:

1. **La IA es el Centro Cognitivo (El Alma):** La toma de decisiones, la evaluación contextual, la poda de opciones mediante razonamiento en árbol (*Tree-of-Thought*) y el discernimiento de intenciones radican en el modelo de lenguaje (SLM/LLM). El modelo no es un simple autocompletador, sino el núcleo soberano de cómputo y gobernanza.
2. **Co-Work Simbiótico Humano-IA (HITL):** El humano conserva la soberanía ejecutiva de negocio: autoriza respuestas críticas, anula despachos incorrectos o habilita el Modo Autónomo bajo supervisión. La interacción humana se realiza a nivel de intenciones estratégicas, eliminando la fricción de tareas rutinarias.
3. **Resignificación del Código Tradicional (Tools & Skills):** Los lenguajes tradicionales (Python, JavaScript, C++, SQL) no desaparecen; se resignifican como **Tools deterministas al servicio del Agente**. La IA decide cuándo invocar la base de datos PostgreSQL, cuándo disparar el WebSocket de Baileys o cuándo consultar un vector de embeddings.
4. **Adopción Orgánica y Consentimiento Informado (Cero Caja Negra):** Queda estrictamente prohibido imponer ejecutables cerrados o scripts con datos ajenos hardcodeados. El alumno recibe un entorno abierto, con código fuente auditable, explicaciones de arquitectura y asistentes agénticos que solicitan su OK explícito antes de cualquier modificación.

---

## 2. Vocabulario Técnico Fundamental de Silicio e IA

| Término Técnico | Área de Cómputo | Definición y Rol en el Sistema |
| :--- | :--- | :--- |
| **SLM (Small Language Model)** | Inferencia Local | Modelos optimizados (1B a 8B parámetros) diseñados para ejecutarse en silicio local (CPU/NPU/GPU modesta) con latencias sub-segundo, como el adaptador QLoRA `whatsapp-specialist`. |
| **HITL (Human-in-the-Loop)** | Arquitectura Agéntica | Patrón arquitectónico donde el Agente genera propuestas de acción y un humano valida, edita o descarta en tiempo real antes de la ejecución física externa. |
| **pgvector** | Base de Datos Vectorial | Extensión nativa de PostgreSQL 16 que permite almacenar y consultar vectores densos (embeddings) con operadores de distancia coseno (`<=>`) y producto interno (`<#>`), indexados vía HNSW. |
| **HNSW (Hierarchical Navigable Small World)** | Búsqueda de Similitud | Estructura de grafo multicapa para búsqueda de vecinos más cercanos (ANN) que ofrece tiempos de consulta $O(\log N)$ con altísima exhaustividad y mínimo consumo de memoria. |
| **Baileys SOTA** | Protocolos de Red | Librería Node.js que implementa directamente el protocolo WebSocket nativo de WhatsApp Web (`wss://web.whatsapp.com/ws/chat`) eliminando el uso de navegadores headless Chrome o Puppeteer. |
| **Pairing Code (8 dígitos)** | Autenticación Criptográfica | Mecanismo oficial de vinculación de WhatsApp que sustituye el escaneo de QR por un código numérico temporal negociado por Noise Handshake entre cliente y teléfono. |
| **Web Audio Oscilloscope** | Frontend Reactivo | Renderizado continuo en HTML5 Canvas con síntesis acústica en microsegundos mediante `AudioContext` y moduladores sinusoidales en respuesta a eventos de red. |
| **Tree-of-Thought (ToT)** | Razonamiento Agéntico | Técnica cognitiva donde la IA ramifica múltiples caminos de solución, evalúa estados intermedios y retrocede (*backtracking*) ante callejones sin salida. |
| **Soberanía Tecnológica** | Seguridad / Privacidad | Principio por el cual los datos, modelos, pesos y bases de datos residen en la infraestructura local del alumno sin dependencia de nubes cerradas ni filtración de credenciales. |

---

## 3. Desmitificación Crucial: ¿Qué es LoRA en IA y por qué NO es MQTT/LoRa?

> [!CAUTION]
> **ADVERTENCIA DE CÁTEDRA (NO CONFUNDIR):**  
> En ingeniería coexisten dos tecnologías con la misma sigla pero de naturalezas completamente distintas:
> 1. **LoRa en Telecomunicaciones / IoT:** Es *Long Range Radio*, un esquema de modulación de radiofrecuencia (chirp spread spectrum) para redes de sensores de baja potencia y largo alcance, frecuentemente asociado a **LoRaWAN** y al protocolo de mensajería ligera **MQTT**.
> 2. **LoRA en Inteligencia Artificial:** Es **Low-Rank Adaptation** (*Edward Hu et al., Microsoft, 2021*), un método puramente matemático de álgebra lineal para adaptar modelos de lenguaje masivos congelando sus pesos preentrenados y descomponiendo matrices de actualización.

### Formulación Matemática de LoRA en IA

En un modelo Transformer convencional, una capa lineal densa (como las proyecciones de atención Query, Key, Value o Feed-Forward) realiza la operación:

$$h = W_0 \cdot x$$

donde $W_0 \in \mathbb{R}^{d \times k}$ es la matriz de pesos preentrenada congelada.

Durante un *Full Fine-Tuning*, se busca aprender una matriz $\Delta W \in \mathbb{R}^{d \times k}$ completa. Si $d = 4096$ y $k = 4096$, $\Delta W$ contiene más de 16.7 millones de parámetros en punto flotante por capa. En un modelo de 7B u 8B parámetros, guardar los estados del optimizador AdamW exige triplicar el consumo de VRAM, provocando fallos *Out of Memory* en hardware estándar.

Basándose en la **Hipótesis del Rango Intrínseco** (Aghajanyan et al., 2020), LoRA descompone $\Delta W$ en el producto de dos matrices de rango bajo:

$$\Delta W = B \cdot A$$

donde $B \in \mathbb{R}^{d \times r}$ y $A \in \mathbb{R}^{r \times k}$, con rango $r \ll \min(d, k)$ (típicamente $r \in \{8, 16, 32, 64\}$).

La salida de la capa adaptada se calcula como:

$$h = W_0 \cdot x + \frac{\alpha}{r} (B \cdot A) \cdot x$$

- **Congelamiento Total:** $W_0$ no recibe gradientes; se ahorra hasta el 99.9% de memoria de optimizador.
- **Inicialización Canónica:** La matriz $A \sim \mathcal{N}(0, \sigma^2)$ y la matriz $B = 0$. Por lo tanto, al inicio $B \cdot A = 0$, garantizando que el modelo comience con su rendimiento original intacto.
- **Factor de Escala $\frac{\alpha}{r}$:** Estabiliza los gradientes independientemente del rango $r$.
- **Fusión en Cero Latencia:** Para inferencia final, se puede calcular $W = W_0 + \frac{\alpha}{r}(B \cdot A)$ físicamente en memoria, eliminando cualquier penalización de latencia en producción.

---

## 4. ¿Qué es QLoRA (Quantized Low-Rank Adaptation)?

Presentado en 2023 por Tim Dettmers et al. (Universidad de Washington), QLoRA lleva la eficiencia al extremo al cuantizar el modelo base a **4 bits** sin degradar el rendimiento de aprendizaje.

### Los Tres Pilares de QLoRA:
1. **Formato 4-bit NormalFloat (NF4):** Tipo de dato de información teóricamente óptimo para pesos que siguen una distribución normal con media cero. Supera con creces a INT4 y FP4 estándar.
2. **Doble Cuantización (Double Quantization - DQ):** Cuantiza las constantes de cuantización de los bloques de memoria (de 32 a 8 bits), ahorrando ~0.37 bits por parámetro (~3 GB en modelos grandes o cientos de MBs en 7B).
3. **Optimizadores Paginados (Paged Optimizers):** Utiliza memoria unificada de CUDA para paginar picos de estados de optimizador entre GPU y memoria RAM del host, previniendo los errores CUDA Out of Memory (OOM).

---

## 5. Arquitectura del Aparato Multicanal HITL

La consola opera en `http://localhost:5055`:
- **Osciloscopio en Canvas HTML5:** Haz rotatorio a 60 FPS continuos con destellos en los satélites de WhatsApp (135°), Telegram (270°) y Email (36°).
- **Web Audio API:** Síntesis de ondas acústicas en tiempo real (`AudioContext`) con modulación de frecuencia ante cada mensaje entrante.
- **Cockpit Human-in-the-Loop:** Tarjetas en vivo con la propuesta de respuesta del SLM local. Permite edición en el acto, botón `[✓ Responder]` (despacho real) y `[✕ Anular]`.
- **Modo Autónomo:** Interruptor `[⚡ MODO AUTO]` para atención 24/7 sin intervención humana cuando el docente lo autoriza.

### Canales Integrados:
1. **WhatsApp:** Gateway Baileys v6.7+ en puerto 5050 sobre WebSocket nativo directo. Soporta mensajes individuales, grupos, notas de voz, imágenes y documentos. Vinculación instantánea por Pairing Code de 8 dígitos.
2. **Telegram:** Telegram Bot API (`getUpdates` y `sendMessage`) con token soberano de `@BotFather`.
3. **Gmail:** Google Gmail API con credenciales OAuth locales y firma académica estricta:  
   *Docente investigador independiente Garcia Traba, Ariel H*

---

## 6. Agenda Semántica con pgvector en PostgreSQL 16

La tabla `agenda_semantica` almacena compromisos, pedidos de cotización y temas docentes con representación vectorial para búsqueda semántica:

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS agenda_semantica (
    id SERIAL PRIMARY KEY,
    contact_name VARCHAR(150) NOT NULL,
    contact_channel VARCHAR(50) NOT NULL,
    contact_identifier VARCHAR(150),
    topic TEXT NOT NULL,
    action_item TEXT NOT NULL,
    due_date TIMESTAMP NULL,
    raw_message TEXT,
    embedding vector(1536),
    status VARCHAR(50) DEFAULT 'PENDIENTE',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_agenda_semantica_embedding 
ON agenda_semantica USING hnsw (embedding vector_cosine_ops);
```

### Consulta Semántica en Lenguaje Natural:
```sql
SELECT id, contact_name, contact_channel, topic, action_item, due_date,
       1 - (embedding <=> %(v_query)s) AS similitud
FROM agenda_semantica
WHERE status = 'PENDIENTE'
ORDER BY embedding <=> %(v_query)s ASC
LIMIT 5;
```

---

## 7. Guía de Instalación Orgánica para el Alumno (Agent-First)

El repositorio entregable está completamente anonimizado:
1. **Ejecutar:** `scripts\setup_entorno.bat` (instala pip, npm y crea tablas en PostgreSQL 16).
2. **Iniciar:** `scripts\iniciar_sistema.bat` (levanta Baileys en 5050 y Flask en 5055).
3. **Vincular en Navegador (`http://localhost:5055`):**
   - Clic en `[📱 WhatsApp]`: Tipea tu celular y genera tu código de 8 dígitos.
   - Clic en `[✈️ Telegram]`: Pega el Token de tu bot de `@BotFather`.
   - Clic en `[📬 Sync Emails Reales]`: Conecta tu cuenta Gmail.
