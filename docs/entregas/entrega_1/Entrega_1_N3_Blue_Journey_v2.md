# BLUE JOURNEY

Sistema Agéntico para Investigación, Análisis Musical y Descubrimiento en Jazz y Blues

![Encabezado de página: Centro de e-Learning UTN BA — www.centrodeelearning.com](img/entrega1_encabezado.png)

**UNIVERSIDAD TECNOLÓGICA NACIONAL · FRBA · CENTRO DE E-LEARNING**<br>
**CURSO AVANZADO DE SISTEMAS AGÉNTICOS, ORQUESTACIÓN Y CÓMPUTO LOCAL**<br>
*TRABAJO DE FIN DE CICLO — ENTREGA 1: DISEÑO DE SISTEMAS AGÉNTICOS, GRAFOS Y PRESUPUESTO DE CÓMPUTO | NIVEL 3: INGENIERÍA DE AGENTES AUTÓNOMOS*

![Imagen de portada: dos profesionales analizan un diagrama de arquitectura agéntica en una mesa táctil](img/entrega1_portada.jpeg)

> **◆ INGENIERÍA AGÉNTICA FORMAL: PREVENCIÓN DE BUCLES Y GOBERNANZA DE TOKENS**<br>
> ESTA ENTREGA SPEC-DRIVEN NO EXIGE PROGRAMACIÓN COMPLETA, SINO ARQUITECTURA AGÉNTICA RIGUROSA.

**Equipo: Lucas Vallejos · Juan Manuel Alvares · Nicolás Collovati**

Entrega 1 · Diseño Spec-Driven de Sistemas Agénticos · Noviembre 2026

## PORTADA FORMAL Y FICHA TÉCNICA

| **Campo de Ficha Técnica** | **Especificación del Equipo** |
| --- | --- |
| Nombre del Proyecto | Blue Journey: Sistema agéntico para investigar, analizar y descubrir jazz y blues (dirigido a oyentes principiantes e intermedios).<br>Modalidad de ejecución: Webapp exploratoria respaldada por arquitectura híbrida multi-modelo — SLM local (Ollama) para routing, extracción y privacidad de perfil + LLM de razonamiento vía API para síntesis y arbitraje del Critic. |
| Integrantes y Roles | Lucas Gabriel Vallejos: Negocio · Nicolás Collovati: Datos · Juan Manuel Alvares: Arquitectura y Lógica.<br>(Co-diseño transversal de UX, Cómputo y validación entre los tres integrantes; ajuste fino en etapa de implementación). |
| Área / Dominio de Aplicación | Cultura, musicología aplicada y descubrimiento musical: recomendación explicable e investigación fundamentada de álbumes de jazz y blues. |
| Organización Destinataria | Proyecto académico (UTN FRBA).<br>Destinatario directo: oyentes principiantes e intermedios de jazz y blues que construyen su colección.<br>Proyección futura: disquerías independientes asociadas en links de compra (fuera del alcance de Entrega 1). |
| Resumen Ejecutivo (Abstract) | Blue Journey es una Webapp agéntica exploratoria diseñada para asistir a oyentes principiantes e intermedios en la investigación histórica, el análisis musical trazable y el descubrimiento explicable de álbumes de jazz y blues. A diferencia de un flujo determinístico rígido o un prompt monolítico —que colapsan ante consultas abiertas, fuentes dispersas o contextos crecientes—, la arquitectura separa la ingesta automatizada de catálogo del razonamiento adaptativo mediante un único Agente Coordinador en bucle ReAct acotado. El Coordinador opera exclusivamente a través de herramientas MCP tipadas (contratos JSON Schema), bajo el gobierno determinístico de un Harness que administra permisos, cuotas y condiciones de corte firme (Hard Stops), mientras un Critic evaluador (T ≈ 0) audita citas, alcance y consistencia antes de responder o aplicar abstención fundamentada. La persistencia híbrida integra contexto inmutable precargado (CAG/KV-Cache), memoria de trabajo compactable, almacenamiento soberano en PostgreSQL + pgvector (búsqueda híbrida BM25 y vectorial), grafo de relaciones (GraphRAG) con resolución de entidades y memoria episódica/transaccional separando estrictamente las capas Documentado y Analizado. Finalmente, una estrategia multi-modelo (SLM local vía Ollama para routing, extracción y privacidad de perfiles + LLM de razonamiento en la nube para síntesis y arbitraje) acota el Worst-Case Token Cost por consulta y garantiza escalabilidad medible frente a un baseline determinístico. |

## SECCIÓN 1 · JUSTIFICACIÓN DE AUTONOMÍA Y CASO DE NEGOCIO

### 1.1 El Problema Dinámico no Lineal y Valor Medible

Acercarse al jazz y al blues despierta una curiosidad que excede la escucha pasiva: ¿qué distingue a una interpretación de otra?, ¿cómo se conectan músicos, sesiones y estilos?, y ¿por dónde continuar explorando? Responder con fundamento exige integrar información dispersa entre discografías, sesiones de grabación y análisis musicales que suelen requerir formación técnica previa que el oyente inicial no posee.

Varias funciones de Blue Journey —consultar créditos de un disco, listar pistas o filtrar por época— siguen procedimientos previsibles y continuarán resolviéndose con programación determinística (consultas SQL). Ese sistema convencional será nuestro baseline de comparación. La autonomía agéntica se justifica únicamente cuando una consulta en lenguaje natural exige investigar y adaptar la estrategia en función de la evidencia intermedia encontrada, por ejemplo: «Escuché Kind of Blue y me gustó; ¿qué otro álbum muestra una forma distinta de improvisar?», «Quiero incursionar en jazz japonés según mis preferencias actuales» o «Me gustaría algo como Coltrane, pero centrado en piano».

Frente a estos pedidos abiertos, tanto un flujo lineal rígido (condicionales fijos o automatizaciones secuenciales) como un prompt monolítico fracasan por tres causas concretas: (1) rutas de decisión no predecibles —un candidato puede tener créditos contradictorios entre ediciones o carecer de observaciones armónicas comparables, obligando a replantear la búsqueda—; (2) degradación por «prompt gordo» —enviar catálogos crudos e historiales largos en cada turno dispara el consumo de tokens y diluye la atención del modelo—; y (3) alucinación por sesgo de respuesta —un LLM único sin auditoría tiende a completar lagunas documentales mediante suposiciones probabilísticas—. Por ejemplo, ante «algo como Coltrane, pero centrado en piano», un filtro SQL falla si no existe la etiqueta exacta, y un prompt monolítico puede inventar similitudes; Blue Journey, en cambio, recorre relaciones de sesión (ej. pianistas que grabaron con Coltrane como McCoy Tyner o Tommy Flanagan, o influencias modales paralelas como Bill Evans), verifica evidencia documental y descarta candidatos sin sustento antes de responder.

| **Métrica de Éxito (KPI)** | **Baseline Determinístico** | **Objetivo Medible en Blue Journey** |
| --- | --- | --- |
| **Trazabilidad documental** | Cubre fichas fijas; no justifica relaciones abiertas. | 100% de afirmaciones factuales con fuente, alcance y versión identificable. |
| **Tasa de alucinación / abstención** | No aplica o falla sin explicación ante consultas libres. | 0% de datos inventados; abstención fundamentada cuando falta sustento. |
| **Resolución multi-salto (Multi-Hop)** | Limitada a filtros rígidos preprogramados. | Conexiones verificadas (obra → grabación → músico → sesión → estilo) con explicación clara. |
| **Eficiencia de cómputo** | N/A frente a prompt monolítico (contexto creciente). | Reducción ≥ 60% de tokens en worst-case respecto a un prompt monolítico sin memoria híbrida. |

### 1.2 Definición del Dominio, Fuentes, Reglas de Actuación y Casos Borde

Blue Journey se concibe como una Webapp exploratoria (evitando una interfaz genérica tipo chat): el oyente navega fichas documentales, un grafo visual de sesiones, comparadores de grabaciones y su biblioteca personal editable, asistido por consultas en lenguaje natural para pedidos abiertos. Contempla un catálogo objetivo inicial de 1.000 álbumes de jazz y blues representativos de distintas épocas, escuelas e instrumentaciones, sin dar por garantizada de antemano la cobertura total de datos. Cada incorporación distingue dos capas independientes:

- **Capa Documentado:** Reúne obras, grabaciones, ediciones, orden de pistas, músicos, instrumentos, fechas, sesiones, contexto histórico y fuentes consultadas, conservando explícitamente las discrepancias no resueltas.

- **Capa Analizado:** Incorpora observaciones musicales (tempo, métrica, swing, armonía, progresiones, melodía, roles, forma e improvisación) únicamente cuando existen evidencia comprobable, método declarado (partitura, transcripción humana o estimación automática), alcance definido y permiso de uso.

La factibilidad documental y musical se apoya en las siguientes fuentes (cuya cobertura efectiva y términos vigentes deberán medirse antes de la implementación):

- **Metadatos discográficos — MusicBrainz y Discogs:** MusicBrainz aporta estructura canónica de artistas, obras, grabaciones y lanzamientos bajo licencia CC0 1.0 (sin suministrar audio). Discogs complementa ediciones físicas y créditos comunitarios revisados por pares mediante API autenticada sujeta a sus términos de uso y límites comerciales.[^1]

- **Fragmentos de audio — Deezer API (evaluación condicionada):** La API estándar de desarrolladores limita la escucha a fragmentos de 30 segundos para uso estrictamente personal/no comercial y prohíbe almacenar los archivos de audio o eludir dichas restricciones. Como un recorte de 30 segundos no permite analizar la estructura completa de un tema de jazz ni sustituye permisos de procesamiento masivo, su eventual empleo queda supeditado a autorización explícita.[^2]

- **Datasets académicos candidatos (en evaluación de cobertura):** Para análisis simbólico y acústico trazable se evaluarán tres referentes abiertos: (a) Weimar Jazz Database (WJazzD / Jazzomat), que reúne 456 solos de jazz transcritos manualmente con alturas, cambios armónicos y estructura en SQLite/CSV; (b) FMA (Free Music Archive), corpus con audio bajo licencias Creative Commons y descriptores precalculados; y (c) MTG-Jamendo, con más de 55.000 pistas etiquetadas donde cada grabación conserva su licencia CC individual (discriminando cláusulas no comerciales NC y atribución BY).[^3]

| **Regla de Actuación** | **Criterio Operativo y Manejo de Casos Borde Reales** |
| --- | --- |
| **1. Trazabilidad y Rigor Musical** | Diferencia hechos documentados, resultados estimados e hipótesis críticas. Si dos fuentes discrepan (ej. créditos cambiados o reediciones japonesas con bonus tracks), se conservan ambas versiones sin fabricar consenso. |
| **2. Desambiguación Obra vs. Grabación** | Ante títulos homónimos (ej. múltiples tomas y álbumes con «Blue Monk»), resuelve identidades antes de comparar; una partitura escrita nunca se atribuye automáticamente a una grabación en vivo. |
| **3. Derechos de Uso y Audio Restringido** | Ninguna métrica acústica se reporta sin licencia y método validados. Sin audio autorizado o solo con preview de 30s, el sistema trabaja con datos documentales/simbólicos y declara explícitamente la limitación. |
| **4. Descubrimiento y Personalización** | Combina afinidad y exploración justificada explicando el criterio. Distingue preferencias declaradas de inferidas (permitiendo corrección manual del oyente) y no confunde vínculo histórico con parecido sonoro. |
| **5. Autonomía Acotada y Control Humano** | Operación sujeta a Hard Stops del Harness y auditoría del Critic. Consultas fuera de dominio o inyecciones se rechazan; compras o enlaces a disquerías quedan siempre fuera del LLM bajo control humano. |

## SECCIÓN 2 · TOPOLOGÍA DEL SISTEMA Y GRAFO DE ESTADOS AGÉNTICOS

### 2.1 Arquitectura Cognitiva, Roles y Catálogo de Herramientas (MCP)

Blue Journey organiza su operación alrededor de un único Agente Coordinador de Investigación y Descubrimiento Musical, evitando multiplicar subagentes autónomos cuya utilidad no haya sido demostrada. La ingesta rutinaria y validaciones estructurales corren por procesos automatizados, mientras que el Coordinador interviene en consultas abiertas mediante un bucle cognitivo ReAct (Thought → Action → Observation) acotado, contratos JSON Schema estrictos (Constrained Decoding / esquemas Pydantic) y revisión obligatoria de un Critic (Self-Reflection).

| **Rol en el Grafo** | **Responsabilidad, Temperatura y Límites de Acción** |
| --- | --- |
| **Router Inicial (SLM Local)** | Clasifica la solicitud (ingesta vs. investigación vs. descubrimiento) y filtra pedidos fuera de dominio o intentos de jailbreak (T = 0.0). No redacta respuestas musicales. |
| **Supervisor / Agente Coordinador** | Interpreta la intención, elige herramientas MCP y decide si profundizar, cambiar de vía o sintetizar la explicación (T = 0.1 factual / T = 0.5 descubrimiento). Sin escritura libre en bases soberanas. |
| **Tools MCP Especialistas** | Herramientas tipadas de lectura restringida y staging (SQL, Grafo, RAG híbrido, APIs, perfil). Devuelven datos estructurados con procedencia; no deciden qué investigar. |
| **Critic / Evaluador LLM** | Audita borradores contra la evidencia recuperada (T = 0.0): verifica identidades, citas, alcance y permisos. Aprueba, pide corrección local, solicita más evidencia o fuerza abstención. |
| **Harness Determinístico** | Orquestador en código tradicional: administra Working Memory, permisos, pseudónimos, cuotas, deduplicación de llamadas, Hard Stops (iteraciones/tokens/timeouts) y registro de auditoría. |
| **Human-in-the-Loop Gate (HITL)** | Pide aclaración al oyente ante ambigüedades reales, deriva excepciones críticas de catálogo retenidas y resguarda decisiones de compra y edición de biblioteca personal. |

Toda comunicación entre el Coordinador y las fuentes ocurre mediante herramientas definidas bajo el estándar Model Context Protocol (MCP) —usando transporte local stdio para bases internas y perfiles privados, y conectores controlados para APIs externas—. Si una invocación presenta parámetros mal formados, el validador de esquema intercepta la excepción y la devuelve como Observation para autocorrección dentro del presupuesto:

| **Herramienta MCP** | **Modo / Transporte** | **Entrada / Salida Tipada (JSON Schema) y Restricción** |
| --- | --- | --- |
| **sql\_get\_catalog\_facts** | Lectura · stdio local | Entidad (obra/grabación/edición) → créditos, pistas, discrepancias y estado de verificación en capa Documentado. |
| **graph\_traverse\_relations** | Lectura · stdio local | Entidad semilla + máx. 2 saltos → subgrafo trazable (músicos, sesiones, sellos, estilos) en GraphRAG. |
| **rag\_hybrid\_search** | Lectura · stdio local | Query + filtros de permiso → top-k ≤ 6 fragmentos (BM25 + pgvector) con URL/ID de fuente y score. |
| **analizado\_get\_features** | Lectura · stdio local | ID grabación/pasaje → secuencias simbólicas o métricas con método, unidad y bandera de licencia válida. |
| **fetch\_external\_metadata** | Lectura · API acotada | Consulta MusicBrainz/Discogs bajo rate-limit; el texto externo entra etiquetado como dato no confiable (sanitizado). |
| **profile\_get\_context** | Lectura · stdio local | ID pseudonimizado → biblioteca personal y preferencias (declaradas vs. inferidas) aisladas de otros usuarios. |
| **staging\_propose\_write** | Staging · Harness | Propuesta de alta, episodio o cambio → pasa por validadores determinísticos antes de persistir; nunca escritura libre. |

### 2.2 Topología General y Recorridos Operativos

La Figura 1 sintetiza la arquitectura de dos vías: separa los validadores determinísticos que controlan la incorporación de registros al catálogo frente al Critic LLM que evalúa las respuestas del Coordinador, dejando ambos flujos bajo el gobierno transversal de permisos y cuotas del Harness.

![Figura 1. Arquitectura general de Blue Journey](img/entrega1_figura1.png)

***Figura 1. Arquitectura general de Blue Journey: separación entre ingesta determinística y consulta agéntica bajo gobierno del Harness.***

#### 2.3.1 Recorrido 1 — Incorporación al catálogo y alta en biblioteca personal

Cuando se procesa un lote inicial o un usuario agrega un álbum, el flujo distingue el alta inmediata en la biblioteca personal (privada y sin demoras) de la publicación en el catálogo compartido. Esta última ejecuta resolución de entidades para evitar duplicados, recupera fuentes documentales, prepara Documentado y —solo cuando existen evidencia y licencias válidas— genera observaciones de Analizado. Los validadores automáticos publican los datos aptos con su estado, registran faltantes como pendientes y retienen casos con conflicto crítico para revisión HITL sin interrumpir el resto del lote (Figura 2).

![Figura 2. Recorrido de incorporación al catálogo compartido](img/entrega1_figura2.png)

***Figura 2. Recorrido de incorporación al catálogo compartido frente al alta inmediata en biblioteca personal.***

#### 2.3.2 Recorrido 2 — Investigación musical bajo demanda

Ante consultas sobre obras, sesiones o comparaciones entre grabaciones, el Coordinador consulta primero el catálogo local y episodios previos. Si requiere profundizar, selecciona herramientas MCP dentro del presupuesto del Harness y contrasta las evidencias antes de redactar. Si el Critic detecta solo un error de cita, alcance o redacción sobre evidencia ya presente en la Working Memory, el flujo retorna a corrección local sin consumir nuevas llamadas externas; solo vuelve a herramientas si falta sustento y queda cuota disponible (Figura 3).

![Figura 3. Investigación musical bajo demanda](img/entrega1_figura3.png)

***Figura 3. Investigación musical bajo demanda con bucle ReAct acotado, corrección local y Hard Stop.***

#### 2.3.3 Recorrido 3 — Descubrimiento musical explicable

Parte del perfil aislado del oyente (preferencias declaradas frente a inferidas, corregibles por el usuario) y combina dos estrategias complementarias: afinidad (conexiones históricas, músicos de sesión o rasgos compatibles) y exploración (propuestas sorprendentes pero justificables). Si una vía no arroja candidatos fundamentados, realiza backtracking acotado hacia la alternativa restante y el Critic verifica que cada recomendación explique el porqué sin confundir vínculo histórico con similitud acústica (Figura 4).

![Figura 4. Descubrimiento musical combinando afinidad y exploración](img/entrega1_figura4.png)

***Figura 4. Descubrimiento musical combinando afinidad y exploración con validación del Critic.***

### 2.4 Controles Transversales, Seguridad y Defensa contra Prompt Injection

| **Control Transversal** | **Mecanismo Técnico de Cumplimiento** |
| --- | --- |
| **Trazabilidad y Validación** | Contratos JSON Schema obligatorios (Constrained Decoding) en salidas de Tools y Coordinador; toda afirmación exige fuente, alcance y estado antes de superar el Critic. |
| **Seguridad y Prompt Injection** | Reseñas y textos externos (incluso en otros idiomas o metadatos incrustados) se encapsulan como datos pasivos no confiables; el Router SLM filtra jailbreaks. |
| **Reglas Críticas fuera del LLM** | Permisos de licencia, cuotas, validación de escritura en catálogo compartido y pasarelas de compra nunca quedan a criterio libre del modelo: los ejecuta el Harness. |
| **Abstención y HITL** | Ante evidencia insuficiente o agotamiento de límites, entrega lo comprobado declarando faltantes o se abstiene; ambigüedades críticas escalan a aclaración humana. |

## SECCIÓN 3 · PERSISTENCIA HÍBRIDA Y ARQUITECTURA DE MEMORIA

Para evitar que sesiones prolongadas de investigación desborden la ventana de atención o degraden la precisión, Blue Journey desacopla cuatro funciones lógicas de memoria y una capa inmutable en caché (CAG). Como stack objetivo candidato para implementación se adopta PostgreSQL + extensión pgvector (descartando SQLite por problemas de concurrencia multi-agente y multi-usuario) combinado con un grafo de relaciones reconstruible (GraphRAG), sujeto a validación empírica.

| **Familia de Memoria / Capa** | **Implementación Técnica Propuesta y Resguardo** |
| --- | --- |
| **Contexto Base Cacheado (CAG / KV-Cache)** | Reglas de rigor musical, ontología de dominio, guardrails y definiciones de Tools MCP precargadas (en inglés técnico) para evitar re-tokenizar el sistema en cada turno. |
| **Memoria de Corto Plazo (Working Memory)** | Estado volátil de la consulta administrado por el Harness: objetivo, entidades resueltas, referencias a evidencia y pasos ejecutados. Se compacta al finalizar. |
| **Memoria Semántica y Episódica (RAG + GraphRAG)** | PostgreSQL + pgvector (búsqueda híbrida BM25 + densidad vectorial con índices HNSW) + Grafo de relaciones trazables (GraphRAG) + repositorio de episodios con fecha de vigencia. |
| **Memoria Transaccional / Hechos (Auditoría)** | Tablas relacionales en PostgreSQL para afirmaciones, fuentes, versiones, discrepancias, estados de verificación/licencia y eventos de perfil pseudonimizados. |

![Figura 5. Arquitectura lógica de persistencia híbrida](img/entrega1_figura5.png)

***Figura 5. Arquitectura lógica de persistencia híbrida: separación entre memoria operativa, almacenamiento soberano e índices reconstruibles.***

### 3.1 Memoria de Trabajo y Prevención del «Prompt Gordo»

Cada solicitud abre un estado de ejecución acotado en el Harness. Si el usuario consulta diferencias entre dos interpretaciones, la Working Memory guarda únicamente los IDs resueltos, las herramientas consultadas, las observaciones recuperadas y las vías descartadas; los documentos completos permanecen en almacenamiento externo y el Coordinador recibe solo citas y fragmentos seleccionados. Al cerrar la consulta o cambiar de tema, el sistema aplica compactación de contexto, descartando trazas efímeras y promoviendo a memoria episódica solo hallazgos concluyentes con evidencia verificada.

### 3.2 Memoria Episódica y Semántica: Búsqueda Híbrida y GraphRAG

La memoria semántica combina tablas SQL para consultas exactas con recuperación híbrida en textos (BM25 + similitud coseno en pgvector con chunks de ~500 tokens y overlap de ~50) y un grafo de conocimiento sobre tripletas ontológicas (obra → grabación → sesión → músico → sello/estilo). El grafo incorpora Entity Resolution para desambiguar nombres y soporta dos modos de consulta: Búsqueda Local (vecindad de 1–2 saltos para responder «¿en qué sesiones compartió estudio Bill Evans con Paul Chambers?») y Búsqueda Global (agrupaciones temáticas por comunidades para panoramas como «¿qué rasgos definen la transición del hard bop al jazz modal?»). Los Episodios guardados validan vigencia y permisos antes de reutilizarse.

Para contrastar rasgos musicales en Analizado se distinguen cuatro representaciones complementarias (ninguna asume audio si faltan permisos):

- **1. Embedding textual:** Localiza reseñas y descripciones semánticas similares; nunca prueba semejanza acústica directa.

- **2. Representación simbólica:** Conserva acordes, cifrados, notas y secuencias rítmicas explícitas con su alcance (obra, toma o pasaje).

- **3. Vector de descriptores normalizados:** Agrupa atributos compatibles (ej. tempo con unidad definida) solo si existen datos y criterio de comparación válidos.

- **4. Embedding de audio:** Línea abierta sujeta a licencias verificadas y validación empírica específica sobre jazz y blues.

### 3.3 Memoria Transaccional, Hechos, Permisos y Privacidad

Cada afirmación relevante registra valor, entidad, alcance, fuente, localizador, fecha, método de obtención, versión y estado de verificación (verificado, documentado sin corroboración, contradictorio, no localizado o no aplicable), junto con el estado de autorización por tipo de uso. La privacidad de los perfiles personales se resguarda mediante aislamiento lógico y pseudonimización de identificadores antes de enviar contexto a modelos externos.

| **Operación de Escritura** | **Política de Control y Mantenimiento de Índices** |
| --- | --- |
| **Alta en biblioteca personal** | Inmediata dentro del perfil aislado del usuario; nunca altera el catálogo compartido ni la vista de otros oyentes. |
| **Publicación en catálogo compartido** | Solo mediante procesos autorizados tras desambiguar identidad, validar esquema, contrastar fuentes y confirmar permisos. |
| **Discrepancias y rectificaciones** | Las contradicciones entre fuentes se preservan visibles con sus versiones; si un dato se rectifica o restringe, el grafo y los índices vectoriales derivados se reconstruyen. |

### 3.4 Caso Integrador: Recuperación Combinada para Comparación Armónica

Ante «¿Cómo cambia la interpretación armónica de una composición entre dos grabaciones?», el sistema desambigua primero la obra y las dos grabaciones en Documentado + Grafo (activando HITL si el título es ambiguo). Luego consulta en paralelo Analizado (secuencias simbólicas por pasaje) y RAG híbrido (cifrados o transcripciones con permiso). Dado que el cifrado estándar de una obra no prueba los acordes ejecutados en una grabación en vivo, el Critic audita identidad, citas, método y alcance antes de aprobar o exigir abstención (Figura 6).

![Figura 6. Flujo de recuperación combinada para comparación armónica](img/entrega1_figura6.png)

***Figura 6. Flujo de recuperación combinada para comparación armónica entre dos grabaciones.***

## SECCIÓN 4 · INGENIERÍA DE COSTOS, LATENCIA Y PREVENCIÓN DE BUCLES INFINITOS

### 4.1 Presupuesto Formal de Tokens por Invocación (Worst-Case Token Cost)

Para asegurar previsibilidad económica y evitar desbordes de contexto, el Harness impone un tope formal calculado multiplicando las iteraciones máximas permitidas por la ventana acotada de cada etapa. Además, redactar los prompts internos y esquemas de herramientas en inglés técnico reduce ~30% los tokens consumidos manteniendo todas las salidas al usuario en español:

**Worst-Case Tokens = T\_base(CAG) + N\_max × (T\_WM + T\_obs + T\_coord) + D\_max × T\_draft + C\_max × (T\_evid + T\_critic)**

| **Componente del Consumo** | **Caso Típico (1 salto)** | **Peor Escenario Acotado (Worst-Case)** |
| --- | --- | --- |
| **Router SLM Local (clasificación + guardia)** | ~450 tokens (costo API $0, local) | ~600 tokens (costo API $0, local) |
| **Contexto Base (CAG / Schemas en inglés)** | ~1.500 tokens (hit en KV-Cache de sesión) | ~1.500 tokens por consulta (miss de caché) |
| **Pasos ReAct Coordinador + Tools (top-k ≤ 6)** | 1 paso: 1.800 in + 450 out = 2.250 | N\_max = 4 pasos: 4 × (2.500 in + 500 out) = 12.000 |
| **Síntesis de Explicación (Coordinador)** | 1 borrador: 1.800 in + 600 out = 2.400 | D\_max = 2 borradores: 2 × (3.000 in + 900 out) = 7.800 |
| **Auditoría Critic (T ≈ 0.0)** | 1 pasada: 1.850 in + 250 out = 2.100 | C\_max = 3 pasadas: 3 × (2.600 in + 300 out) = 8.700 |
| **TOTAL ACOTADO POR CONSULTA** | 8.250 tokens API (+ 450 local SLM) | 30.000 tokens API exactos (Hard Cap) |
| **Presupuesto de Latencia (SLA objetivo)** | 2,0 – 4,5 s (SQL + RAG local) | ≤ 25,0 s timeout global (5 s máx./API externa) |

### 4.2 Condiciones de Corte Firme (Hard Stops) y Circuitos de Protección

Las condiciones de corte residen exclusivamente en el código determinístico del Harness —nunca en instrucciones blandas del prompt—. Al activarse cualquier umbral, la ejecución se detiene y registra el motivo para auditoría:

| **Circuito / Parámetro** | **Umbral Firme** | **Comportamiento ante Activación** |
| --- | --- | --- |
| **max\_coordinator\_steps** | 4 iteraciones ReAct | Fuerza síntesis con la evidencia disponible o abstención fundamentada. |
| **max\_tool\_calls** | 5 invocaciones / consulta | Bloquea nuevas llamadas MCP; obliga a evaluar si la evidencia actual alcanza. |
| **max\_critic\_retries** | 3 evaluaciones máx. | Si falla la 3.ª verificación (máx. 2 borradores + verificación de cierre), aborta generación y entrega parcial explícito o abstención (o escala a HITL en catálogo). |
| **dedup\_tool\_guard** | 0 repeticiones exactas | Detecta tool + argumentos repetidos o bucle de disculpas vacías; inyecta error determinístico y fuerza cambio de vía o corte. |
| **token\_budget\_cap** | 30.000 tokens / consulta | Corta antes de la siguiente llamada LLM y cierra el episodio marcando límite alcanzado. |
| **timeout y circuit\_breaker** | 25 s global / 5 s por API | Ante caída o rate-limit de MusicBrainz/Discogs, degrada grácilmente a caché/base local PostgreSQL. |

### 4.3 Estrategia Multi-Modelo y Optimización de Cómputo

| **Capa / Rol Asignado** | **Tipo de Modelo y Entorno** | **Justificación de Costo, Latencia y Privacidad** |
| --- | --- | --- |
| **Routing, Guardrails y Extracción JSON** | SLM Local (Ollama · 3B–8B cuantizado / fine-tuned, T = 0.0) | Latencia sub-segundo, costo API $0, frena consultas fuera de tema y maneja preferencias del perfil sin salir de la máquina local. |
| **Embeddings y Búsqueda Semántica** | Modelo local ligero (all-MiniLM-L6-v2 / nomic-embed-text) | Vectorización local en CPU/GPU modesta sobre PostgreSQL + pgvector sin consumo de cuotas externas. |
| **Agente Coordinador (Investigación / Descubrimiento)** | LLM de razonamiento medio/alto vía API (OpenRouter / AI Studio / Groq con carrusel de fallback) | T = 0.1 en investigación factual y T = 0.5 en exploración; la rotación de proveedores evita bloqueos por RPM en picos. |
| **Critic / Arbitraje Final** | LLM de alta precisión / razonamiento (T = 0.0) | Evalúa borradores frente a evidencia ya filtrada (1–3 pasadas cortas), maximizando rigor con bajo volumen. |

### 4.4 Traza Ilustrativa de Ahorro y Compactación entre Consultas

En una consulta compleja como comparar la armonía de dos tomas de «Blue in Green», el Router SLM local resuelve intención sin gasto externo; tras cargar la base CAG (~1.500 tokens), el Coordinador invoca sql\_get\_catalog\_facts, analizado\_get\_features y rag\_hybrid\_search (~3 pasos, ~7.500 tokens); redacta el borrador (~2.600 tokens); y si el Critic detecta una imprecisión de alcance en una cita ya recuperada, la corrección local y re-auditoría insumen ~3.800 tokens adicionales sin re-consultar herramientas (~15.400 tokens API totales, ~49% debajo del Hard Cap y ≥ 80% debajo de un prompt monolítico multi-turno). Al cambiar de álbum/foco o superar 6 consultas encadenadas en una sesión de investigación, el Harness compacta el estado en un resumen episódico breve (patrón skill limpiar) para iniciar una nueva ventana limpia sin arrastre.

## SECCIÓN 5 · EXPEDIENTE DE CO-WORK: METAMORFOSIS AGÉNTICA

La arquitectura definitiva de Blue Journey evolucionó mediante cuatro iteraciones documentadas de co-diseño humano-IA y auditoría cruzada entre herramientas (Claude → ChatGPT → revisión de diagramas → consolidación técnica en Antigravity). Cada salto respondió a limitaciones concretas detectadas por el equipo:

| **Fase de Co-Diseño** | **Evolución Crítica de la Arquitectura del Sistema** |
| --- | --- |
| **1. Idea Agéntica Inicial**<br>**(Exploración en Claude)** | Sesión inicial de preguntas en Claude concibiendo un asistente amplio con varios agentes autónomos y análisis acústico directo de discos completos. Se descartó ese borrador por ser demasiado genérico, sobre-complejo y asumir capacidades de audio no comprobadas. |
| **2. Crisis de Alcance, Alucinación y Licencias**<br>**(Replanteo en ChatGPT)** | Al contrastar el diseño con fuentes reales (MusicBrainz, Discogs, previews de 30s en Deezer) afloraron tres fallas críticas: (a) riesgo de alucinar análisis armónicos desde títulos o reseñas; (b) inviabilidad legal/técnica de descargar y procesar audio comercial sin permisos; y (c) desborde de contexto si se acumulaban catálogos e historiales sin límite. |
| **3. Reestructuración Modular Humana y Auditoría**<br>**(ChatGPT + Equipo en Antigravity)** | El equipo impuso decisiones determinantes: (a) separar estrictamente Documentado y Analizado; (b) dejar la ingesta masiva como pipeline determinístico y reducir la agencia a un único Coordinador acotado; (c) introducir Harness determinístico y Critic con abstención fundamentada; (d) auditar los 6 diagramas Mermaid (separando validadores vs. Critic en Fig. 1, incorporando alta personal en Fig. 2 y corrección local sin re-búsqueda en Fig. 3); y (e) definir en Antigravity los 7 contratos MCP, el stack PostgreSQL + pgvector + GraphRAG + CAG, el presupuesto Worst-Case y los Hard Stops. |
| **4. Topología Definitiva Validada** | Sistema híbrido y auditable: SLM local + LLM vía API con caché CAG, único Agente Coordinador en bucle ReAct ≤ 4 pasos, Tools MCP bajo JSON Schema, Critic a T = 0 (máx. 3 pasadas), memoria híbrida con procedencia obligatoria y Hard Stop de 30.000 tokens / 25 s. |

### Mapeo de Cuellos de Botella Resueltos y Decisiones Descartadas

| **Cuello de Botella / Riesgo Detectado** | **Solución Arquitectónica Incorporada** |
| --- | --- |
| **Multiagente prematuro (mayor latencia, costo y fallas de coordinación)** | Consolidación en un único Agente Coordinador para investigación y descubrimiento, con ingesta separada en pipeline determinístico. |
| **Confusión entre partitura escrita y ejecución real en grabación** | Separación estricta Documentado vs. Analizado + verificación de identidad y alcance en Figura 6 y en el Critic. |
| **Re-búsquedas redundantes ante fallos menores de redacción o citas** | Ruta de corrección local en Figura 3 + dedup\_tool\_guard determinístico en el Harness. |
| **Exposición de gustos personales y límites de concurrencia en SQLite** | Adopción de PostgreSQL + pgvector + SLM local con IDs pseudonimizados para perfiles personales. |
| **Análisis acústico automático sobre discos completos sin licencia** | Descartado de Entrega 1; limitado a Documentado, fuentes simbólicas/CC (WJazzD, FMA, MTG-Jamendo) y previews de 30s solo tras autorización. |

## SECCIÓN 6 · RÚBRICA DE EVALUACIÓN (MEDIO CICLO)

| **Criterio Evaluado** | **Peso** | **Estándar Exigido** |
| --- | --- | --- |
| Justificación de Autonomía Agéntica | 20% | Argumentación sólida de por qué se requiere un grafo agéntico y no un flujo determinístico. |
| Topología de Agentes y Control de Flujo | 30% | Grafo de estados completo, con roles nítidos, tools definidas y puertas de corte. |
| Arquitectura de Memoria y Presupuesto | 25% | Gestión de memoria a corto/largo plazo y cálculo estricto de consumo de tokens. |
| Metamorfosis y Trazabilidad de Co-Work | 25% | Evidencia de resolución de cuellos de botella y diseño colaborativo humano-IA. |

[^1]: MusicBrainz (MetaBrainz Foundation): metadatos núcleo bajo CC0 1.0 y documentación/anotaciones bajo CC BY-NC-SA 3.0 — https://musicbrainz.org/doc/About | Discogs: base colaborativa de lanzamientos y Master Releases — https://support.discogs.com/hc/en-us/articles/360008545114-Overview-Of-How-Discogs-Is-Built y términos API — https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use
[^2]: Deezer for Developers: portal y condiciones generales de API (previews de 30s y restricciones de almacenamiento/uso comercial) — https://developers.deezer.com/api y https://cdns-content.dzcdn.net/pdf/CGV-ww.pdf
[^3]: Weimar Jazz Database (Jazzomat Research Project, HfM Franz Liszt Weimar): https://jazzomat.hfm-weimar.de/ | FMA (Free Music Archive Dataset, EPFL): https://github.com/mdeff/fma y arXiv:1612.01840 | MTG-Jamendo Dataset (Music Technology Group, UPF): https://github.com/MTG/mtg-jamendo-dataset
