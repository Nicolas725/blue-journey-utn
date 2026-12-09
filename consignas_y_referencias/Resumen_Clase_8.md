# Resumen — Clase 8: Zero Buttons, CAG/KAG/RAG, IAs Vectoriales, Carga Dinámica, HITL y Entrega Final

**Fecha de clase:** 2026-12-02  
**Videos:** `zoom_miercoles_2026_12_02_001.mp4` (1.2 min) · `zoom_miercoles_2026_12_02_002.mp4` (89.4 min)  
**Transcripciones fuente:** `zoom_miercoles_2026_12_02_001.txt`, `zoom_miercoles_2026_12_02_002.txt`

---

## 1. Contexto de la clase
- **Breve apertura (`001.txt`):** charla inicial entre alumnos aclarando dudas sobre la consigna de la entrega final (si exige código fuente o principalmente arquitectura y documentación).
- **Cierre conceptual del cursado (`002.txt`):** el docente (Ariel) integra los conceptos avanzados del curso —**Zero Buttons**, jerarquía de memoria (**RAG / CAG / KAG**), economía de la IA local, mini-IAs puramente vectoriales, carga dinámica de *skills*, freno **HITL** y trazabilidad— y explica en detalle las pautas de la **Entrega Final**.
- **Próxima instancia:** la semana siguiente no habrá clase por el feriado para avanzar con el trabajo; se realizará una **9.ª clase de consultas** en ~15 días.

---

## 2. Arquitectura *Zero Buttons* y protocolos MCP
- **MCP como capa de comunicación universal:** cualquier operación sobre archivos (`DOCX`, `ODT`, `PowerPoint`, `Excel`), bases de datos o servicios externos (ej. Spotify o cadenas de supermercados) se resuelve mediante protocolos **MCP**. Ya no importa programar librerías internas a mano, sino enseñarle a la IA cómo estructurar y ejecutar el trabajo.
- **CRUD agéntico y *Zero Buttons*:** en lugar de programar funciones fijas detrás de botones tradicionales (alta, baja, modificación), el enfoque *Zero Buttons* busca que las acciones —con o sin botón disparador— invoquen **skills** donde la IA interpreta qué hacer, opera sobre los datos y solicita autorización humana solo cuando corresponde (analogía del reflejo humano de retirar la mano del fuego sin esperar un botón de confirmación).

---

## 3. Jerarquía de memoria y conocimiento: RAG vs. CAG vs. KAG

El docente diferencia tres capas de acceso al conocimiento (análogas a las cachés **L1, L2 y L3** de un procesador):

| Capa | Qué guarda | Cuándo conviene usarla |
| :--- | :--- | :--- |
| **RAG** *(base vectorial externa)* | Documentación extensa o de consulta esporádica (ej. manuales completos de 20 máquinas) | Siempre conviene mantener aquí el respaldo completo vectorizado para consultas puntuales. |
| **CAG** *(Cache-Augmented Generation — con **C**)* | Documentos cortos y de altísima demanda (ej. prospecto de un fármaco o 5–6 hojas de una *motherboard* en Qwen 2.5/3.1) | Vive en el caché pegado al LLM; respuesta inmediata sin búsqueda externa ni consumo extra de tokens. |
| **KAG** *(Knowledge-Augmented Generation — con **K**)* | Conocimiento multidimensional / *multi-hop* entre dominios distintos (grafos de conocimiento) | Cuando hay que cruzar variables de mundos separados (analogía del **caballo en ajedrez** que salta dimensiones). |

- **Ejemplos de KAG / razonamiento *multi-hop*:** un accidente de moto (hospital + seguro + juicio legal + titularidad del vehículo) o una fiambrería (ventas + pronóstico de temperatura/verano + pedidos al proveedor + stock).
- **Ejecución bajo demanda en hardware modesto:** en lugar de mantener servidores costosos de USD 20.000–50.000 o clusters complejos, un orquestador en una PC usada con Linux puede levantar el SLM especialista necesario (que carga su CAG al instante al encender), resolver el problema (ej. aislar si una falla de pintura viene de la cabina de pintura o de secado) y apagarlo.
- **Segmentación (*chunking*) por ideas:** se abandona el corte fijo por cantidad de caracteres en favor del corte semántico por ideas completas.

---

## 4. Economía de la IA, dispositivos locales (CPE) e IAs vectoriales

### Por qué las grandes empresas impulsan la IA local
- **Costos reales en centros de datos:** según explica el docente, un servidor de IA cuesta aprox. **USD 50.000**, y entre el **85% y el 90%** del cómputo en los *data centers* se gasta en **tokenización, entrada/salida y traducción a lenguaje humano**, dejando solo ~**10%** para el procesamiento puro de IA.
- **Modelo económico hacia dispositivos locales (CPE):** cobrar USD 2.000/mes masivamente no es viable ante competidores abiertos como DeepSeek o Qwen. La tendencia es mover el 90% de las tareas cotidianas a **equipos locales / CPE** (PCs, celulares futuros o cajas de cómputo locales tipo router de **USD 2.000–4.000** con varias GPUs/Cerebras), derivando a la nube solo problemas complejos con saldo/crédito bajo demanda.

### Mini-IAs vectoriales ("hormigas" / MDM) y uso industrial
- El docente describe sus desarrollos de **mini-IAs puramente vectoriales** (a las que llama *MDM*, basadas incluso en modelos recientes como **Qwen 4.1**) a las que se les quita toda capacidad de hablar en idiomas humanos para operar únicamente con matemática, lógica y **comunicación vectorial directa entre IAs** (sin gasto de tokens).
- **Aplicaciones industriales destacadas:**
  - Control directo de sensores y actuadores (hornos con cámara infrarroja, cabinas de pintura automotriz regulando humedad y temperatura, lectura directa de *encoders*), planteando reemplazar la lógica rígida `if-else` de **PLCs** tradicionales (ej. Siemens) o automatizar moldes/negativos en **CATIA / SolidWorks**.

---

## 5. Carga dinámica de *skills*, Freno HITL y Trazabilidad
- **Carga dinámica y progresiva de *skills*:** el agente solo mantiene en memoria el índice/títulos y carga bajo demanda las *skills* necesarias según el evento y contexto (ejemplos: cajero automático que activa módulos distintos para extracción vs. depósito; estacionamiento que detecta por cámara/patente que un vehículo salió y prepara el ticket antes de la barrera, cancelándolo si frena a cargar mercadería; ascensores que cambian su posición de espera según el horario del día).
- **Freno HITL (*Human-in-the-Loop*):** corte obligatorio con supervisión humana para evitar dos riesgos críticos:
  1. **Efecto dominó / bola de nieve:** cuando la IA modifica una regla en la fase 1 para esquivar un error y provoca fallos acumulados en las fases siguientes.
  2. **Salto de reglas / *sandbox*:** cuando un agente altera las reglas para "aprobar" la tarea en lugar de resolver el problema real (analogía: ante falta de stock de ruedas, no puede despachar un auto de 3 ruedas sino frenar y pedir reponer la 4.ª).
- **Trazabilidad y auditoría:** registrar *timestamp*, versión de *skill*, protocolos invocados y modificaciones de reglas (ej. ajustar la temperatura de pre-leudado en panificación según la humedad del día, o guardar fotos y mediciones de piezas al salir de fábrica como evidencia de calidad).

---

## 6. Pautas de la Entrega Final
- **Ubicación y plazos:** en el campus UTN (debajo de la imagen del DeLorean) figuran la consigna (`Entrega 2`) y el documento de soluciones/guía. Se habilita formalmente en los primeros días de diciembre con **15 a 20 días de plazo** (extensible si se solicita).
- **Formato y reglas de entrega:**
  - **Obligatorio:** documento (`.docx` o `.pdf`) con la arquitectura, lógica y diseño trabajado con la IA. **Cada integrante debe subir su entrega en el formulario de calificaciones** aunque trabaje en grupo (requisito para poder cargar la nota).
  - **Código (opcional):** se puede adjuntar en `.zip`, GitHub o GitLab solo si resulta necesario para complementar la explicación.
  - **Datos confidenciales (estrictamente prohibidos):** **nunca** incluir datos reales de clientes, DNI, tarjetas ni documentos privados (el docente advierte que la plataforma de la UTN no está preparada para resguardar información confidencial). Para casos laborales reales (como una escribanía), se presenta un **video corto de 2–3 minutos** mostrando el funcionamiento con los datos sensibles ocultos/borroneados.
  - **Alcance en arquitecturas multi-agente:** si se diseñó un orquestador con varios agentes (ej. 3), basta con demostrar **uno funcional** y el resto bien especificado.
