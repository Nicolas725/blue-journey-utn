# UNIVERSIDAD TECNOLÓGICA NACIONAL
## Facultad Regional Buenos Aires — Cátedra de Inteligencia Artificial Agéntica
### Ciclo Lectivo 2026 / 2027 | Prof. Ing. Ariel García Traba

---

# GUÍA DEFINITIVA DE LABORATORIO: FINE-TUNING QLORA EN DIRECTO, DATASET DE WHATSAPP, SKILL Y SERVIDOR MCP

> **Estándar Curricular:** SOTA Internacional (Stanford CS329A / MIT 6.S890 / Paradigma Agéntico 2026-2030)  
> **Hardware de Cómputo:** Google Colab (Tesla T4 16GB Gratis) / Kaggle (2x T4 30h/semana)  
> **Arquitectura:** QLoRA (NF4 + Double Quantization) + Unsloth Silicio Acelerado  
> **Modelo SOTA Seleccionado:** `Qwen/Qwen3-1.5B-Instruct` (Veto explícito sobre series obsoletas Qwen 2.5 conforme a Regla 6)  

---

```
                       ARQUITECTURA DEL LABORATORIO EN VIVO
                       
   [ WhatsApp Chat ]              [ Base de Datos / CSV ]
           │                                 │
           ▼                                 ▼
   ┌────────────────────────────────────────────────────────┐
   │        Skill Pedagógica: finetune-assistant             │
   │  • Parser Regex a ChatML                               │
   │  • Cálculo de Tokens y Costo de Cómputo                 │
   └───────────────────────────┬────────────────────────────┘
                               │
                               ▼
   ┌────────────────────────────────────────────────────────┐
   │       Servidor MCP: mcp-finetuning-bridge               │
   │  1. validate_chatml_dataset(file_path)                 │
   │  2. dispatch_colab_run(dataset_path)                   │
   │  3. monitor_loss()                                     │
   └───────────────────────────┬────────────────────────────┘
                               │ (Túnel Cloudflare / Ngrok / 1-Click)
                               ▼
   ┌────────────────────────────────────────────────────────┐
   │       Clúster GPU Remoto (Google Colab / Kaggle)       │
   │  • GPU Tesla T4 (15 GB VRAM)                           │
   │  • Unsloth Kernel C++ / Triton                         │
   │  • QLoRA 4-bit (NF4) + Adaptadores LoRA (r=16, a=32)   │
   │  • Convergencia en vivo: Pérdida 2.45 -> 0.44           │
   └───────────────────────────┬────────────────────────────┘
                               │
                               ▼
                    [ Adaptadores LoRA / GGUF ]
                               │
                    [ Inferencia Ollama Local ]
```

---

## 1. Fundamentos Matemáticos y Arquitectura QLoRA

### 1.1 ¿Qué es LoRA (Low-Rank Adaptation)?
El fine-tuning completo (Full Fine-Tuning) actualiza todos los pesos de la matriz del modelo $W_0 \in \mathbb{R}^{d \times k}$. Para un modelo de miles de millones de parámetros, almacenar los estados del optimizador AdamW (momentos de primer y segundo orden en FP32) demanda más de 16 bytes por parámetro, volviendo inviable el entrenamiento en hardware accesible.

LoRA congela los pesos originales $W_0$ y descompone la matriz de actualización $\Delta W$ en dos matrices de bajo rango:
$$\Delta W = B \cdot A$$
Donde $B \in \mathbb{R}^{d \times r}$ y $A \in \mathbb{R}^{r \times k}$, con un rango intrínseco $r \ll \min(d, k)$ (típicamente $r=8$ o $r=16$).
La salida de la capa lineal se calcula como:
$$h = W_0 x + \Delta W x = W_0 x + \frac{\alpha}{r} (B \cdot A) x$$
Donde $\alpha$ es una constante de escala fija (habitualmente $\alpha = 2r = 32$).

### 1.2 La Revolución QLoRA: 3 Pilares de Reducción de Memoria
QLoRA (Dettmers et al., 2023) introduce tres innovaciones fundamentales que permiten entrenar modelos en GPUs de consumo o de nivel gratuito (15 GB VRAM):

1. **Normal Float 4 (NF4):**
   A diferencia de la cuantización entera lineal (INT4), que distribuye los intervalos de manera uniforme, los pesos de una red neuronal entrenada siguen una distribución Gaussiana (normal) centrada en cero. NF4 cuantiza la información construyendo cuantiles con áreas equiprobables bajo la curva normal, minimizando la pérdida de precisión teórica.
2. **Doble Cuantización (Double Quantization):**
   Las constantes de escala de cuantización también ocupan memoria (generalmente 32 bits por bloque de 64 parámetros). QLoRA cuantiza estas constantes de escala a 8 bits (FP8), ahorrando aproximadamente $0.37$ bits por parámetro (cerca de 3 GB de ahorro neto en VRAM).
3. **Paged Optimizers (Optimizadores Paginados):**
   Aprovecha las llamadas de memoria paginada de CUDA a la memoria RAM del sistema para evitar errores de tipo `CUDA Out of Memory` durante los picos transitorios de gradientes o secuencias largas.

---

> 🎨 **Nano Banana Prompt (Google Imagen 3):**  
> *A hyper-realistic cinematic 8K wide illustration of deep learning matrix decomposition. On the left, a massive glowing blue neural network weight tensor floating in dark void. On the right, two slim golden crystalline matrices labeled 'Matrix A' and 'Matrix B' multiplying together, casting radiant amber light. Neon glowing schematic diagrams, futuristic engineering laboratory atmosphere, volumetric light beams, sharp macro details.*

---

## 2. La Skill Pedagógica: `finetune-assistant`

### 2.1 Propósito
La Skill `finetune-assistant` transforma al agente de IA del alumno en un asistente de ingeniería de datos y optimización de silicio. Su misión es eliminar las tareas manuales de formateo, validar la integridad del dataset antes de tocar la GPU y traducir requerimientos de negocio a configuraciones hiperparamétricas estables.

### 2.2 Funciones Operativas
1. **Detección Automática de Fuentes:** Reconoce si los datos provienen de un export plano de WhatsApp (`_chat.txt`), de un archivo estructurado `.csv` o si requiere sintetizar ejemplos de razonamiento vía destilación.
2. **Transformación a Formato ChatML:** Asegura que el archivo de salida cumpla con la convención estándar:
   ```json
   {
     "messages": [
       {"role": "system", "content": "Directiva de comportamiento."},
       {"role": "user", "content": "Pregunta o solicitud del cliente."},
       {"role": "assistant", "content": "Respuesta ideal generada."}
     ]
   }
   ```
3. **Auditoría de Silicio:** Calcula el tamaño de contexto recomendado (ej. truncar a 2048 tokens si el $99\%$ de las conversaciones no superan los 800 tokens), evitando desperdicio de memoria en tensores vacíos (padding innecesario).

---

## 3. El Servidor MCP: `mcp-finetuning-bridge`

El servidor MCP opera bajo aislamiento de procesos (vía `stdio` IPC) y expone tres herramientas deterministas:

### 3.1 `validate_chatml_dataset(file_path: str)`
* **Qué hace:** Analiza línea por línea el archivo JSONL.
* **Validaciones estrictas:**
  - Sintaxis JSON correcta en cada registro.
  - Existencia obligatoria de turnos `user` y `assistant`.
  - Prohibición de contenidos vacíos o valores nulos (`null`).
  - Detección de longitud de tokens mediante estimador multilingüe (1 token $\approx$ 3.5 caracteres en español).
* **Retorno:** JSON estructurado con el total de ejemplos válidos, total de tokens, longitud máxima/mínima y tiempo proyectado de entrenamiento en GPU T4.

### 3.2 `dispatch_colab_run(dataset_path: str, colab_tunnel_url: str)`
* **Qué hace:** Despacha el archivo validado hacia el entorno de cómputo remoto.
* **Comportamiento:** Si existe un túnel HTTP activo (FastAPI en Colab vía Cloudflare Tunnel o ngrok), realiza la transmisión automatizada vía HTTP POST multipart. Si el alumno opera de forma manual, genera el comando de verificación y la ruta exacta para arrastrar el archivo al explorador de Colab con un solo clic.

### 3.3 `monitor_loss(colab_tunnel_url: str)`
* **Qué hace:** Monitorea la telemetría del entrenamiento en vivo y renderiza la curva de convergencia.
* **Salida pedagógica:** Muestra el progreso de pasos (ej. `60/60`), el porcentaje de reducción del error de pérdida (de $\approx 2.45$ a $< 0.50$) y un gráfico de convergencia ASCII que permite al alumno visualizar inmediatamente que el modelo ha convergido sin sobreajuste severo.

---

> 🎨 **Nano Banana Prompt (Google Imagen 3):**  
> *Cinematic data visualization interface showing training telemetry of a quantized neural network. Dark glass holographic dashboard with glowing green and cyan line chart showing steep descending loss curve. Subtle numbers and data metrics floating in 3D perspective, sleek dark UI design, Unreal Engine 5 render style, crisp volumetric glow.*

---

## 4. Entornos de Cómputo: Google Colab vs Kaggle

Para la ejecución en directo con los alumnos, existen dos plataformas líderes de cómputo acelerado gratuito:

| Característica | Google Colab (Gratis) | Kaggle (Gratis) |
| :--- | :--- | :--- |
| **GPU Disponible** | 1x NVIDIA Tesla T4 (15 GB VRAM) | 2x NVIDIA Tesla T4 (2x 15 GB) o 1x P100 (16 GB) |
| **Tiempo Semanal** | Dinámico (sujeto a demanda, aprox. 12-20h) | **30 horas fijas semanales** garantizadas |
| **Límite de Sesión** | 12 horas continuas (corte por inactividad a los 90 min) | 12 horas (notebook interactivo) o 9 horas en background |
| **Requisito de Activación** | Cuenta estándar de Google | **Verificación Telefónica por SMS Obligatoria** |
| **Acceso a Internet / Túneles** | Habilitado por defecto | Requiere activar el toggle "Internet on" (previa verificación SMS) |
| **Velocidad de Inicio** | Instantáneo (< 15 segundos) | Rápido (< 40 segundos) |

### 4.1 Evaluación de Cuentas y Cuotas de Silicio
* **En Google Colab:**
  - El nivel gratuito otorga la **GPU Tesla T4 (Compute Capability 7.5)**. Es 100% suficiente para QLoRA con modelos de 1B a 3B parámetros.
  - Para acceder a GPUs de arquitectura Hopper o Ada Lovelace (A100 de 40GB/80GB o L4 de 24GB), Google requiere una suscripción de pago (*Colab Pro* o compra de *Compute Units*). **Para esta clase no es necesario pagar nada**: el stack con Unsloth está optimizado para la T4 gratuita.
* **En Kaggle (Punto Crítico para los Alumnos):**
  - Para que los alumnos puedan usar la GPU y descargar paquetes desde GitHub o Hugging Face, **deben verificar su número de teléfono celular por SMS en los ajustes de su cuenta de Kaggle** (`Settings -> Phone Verification`). Sin este paso, el interruptor de Internet y la opción de GPU permanecen bloqueados.

---

## 5. Selección y Auditoría de Modelos SOTA para la Clase en Vivo (Regla 6)

> [!CAUTION]
> **Veto Explícito de Modelos Obsoletos (Regla 6 / active_vault.SOTA_MODEL_REGISTRY):**  
> Las familias **Qwen 2.5, DeepSeek R1 (1.5B/7B), LLaMA 3.1/3.2, Gemma 2 y GLM 4** han sido superadas y se encuentran formalmente vetadas en el registro SOTA activo. El linaje vigente corresponde a **Qwen 3 (1.5B / 1.7B / 8B / 3.8)**, **DeepSeek V4**, **Mistral Large 3** y **LLaMA 3.3 / 4 Scout**.

```
                            MATRIZ DE SELECCIÓN SOTA (ACTIVA 2026/2027)
                            
  Modelo                    VRAM (4-bit)  Tiempo (60 pasos)  Español   Acceso HF / Licencia
  ─────────────────────────────────────────────────────────────────────────────────────────────
  Qwen/Qwen3-1.5B-Instruct     1.8 GB        5 - 7 min        Nativo    Apache 2.0 [RECOMENDADO SOTA]
  Qwen/Qwen3-1.7B-Instruct     2.1 GB        6 - 8 min        Nativo    Apache 2.0
  DeepSeek-V4-Distill-1.8B     2.2 GB        7 - 9 min        Nativo    MIT
  LLaMA-3.3-8B-Instruct        7.6 GB        25 - 32 min      Excelente Meta Community (Gated)
  Phi-4-14B (SFT LoRA)        12.4 GB        45 - 55 min      Bueno     MIT
```

### Veredicto de Cátedra: `Qwen/Qwen3-1.5B-Instruct`
1. **Generación SOTA Vigente:** Pertenece al linaje Qwen 3 (superando en más de un año de iteración a la serie 2.5), incorporando tokenización optimizada, atención deslizante híbrida y calibración agéntica nativa.
2. **Acceso Inmediato:** Licencia Apache 2.0 abierta; los alumnos no sufren trabas burocráticas de aprobación de claves en Hugging Face durante el vivo.
3. **Margen de Seguridad en Silicio T4:** En 4 bits con Unsloth consume menos de 2 GB de VRAM. Garantiza ejecución fluida con batch sizes de 2 a 4 sin provocar desbordamientos (`CUDA OOM`).
4. **Velocidad de Iteración Pedagógica:** Completa los 60 pasos en 6 minutos, permitiendo a los alumnos evaluar la pérdida en tiempo real e interactuar con el modelo afinado antes de cerrar la clase.

---

## 6. Arquitectura de Integración con WhatsApp

Para vincular agentes y modelos afinados con WhatsApp se contemplan tres arquitecturas:

### Vía 1: Exportación Directa de Chat (`.txt`) — *Ideal para la Clase*
* **Flujo:** Celular -> Abrir conversación -> *Exportar chat sin archivos* -> `_chat.txt`.
* **Procesamiento:** El script `parser_whatsapp_chatml.py` analiza los mensajes, filtra mensajes de sistema y genera el dataset de entrenamiento en segundos.

### Vía 2: WhatsApp Cloud API (Oficial de Meta) — *Producción Corporativa*
* **Requisitos:**
  1. Cuenta en **Meta for Developers** con app de tipo *Business*.
  2. Número de teléfono de prueba con **Phone Number ID**.
  3. Token de acceso (Bearer Token).
* **Para Enviar Mensajes:** Llamado HTTP POST a `https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages`.
* **Para Recibir Mensajes:** Webhook HTTPS (FastAPI) con verificación de token `hub.verify_token`.

### Vía 3: WhatsApp Web Local (Baileys / Node.js) — *Pruebas con Línea Propia*
* **Requisitos:** Servidor local que levanta un cliente WebSocket de WhatsApp. Escaneo único de código QR. Almacena la sesión en un directorio `.wweb_auth` y expone herramientas MCP locales para interactuar con la cuenta.

---

> 🎨 **Nano Banana Prompt (Google Imagen 3):**  
> *Futuristic smartphone hovering over a glowing cybernetic server rack. Encrypted holographic speech bubbles with green glowing text representing chat conversations floating from the phone screen into a glowing AI silicon microprocessor. High-tech communication data highway, clean emerald and slate color scheme, hyper-detailed 3D render.*

---

## 7. Protocolo de Trabajo en Clase (Agent-First para el Alumno)

> [!IMPORTANT]
> **Directiva de Cátedra:** El alumno no tipea comandos de consola. Copia el siguiente prompt y se lo entrega a su IA (Antigravity o Claude Code) para iniciar el laboratorio.

```markdown
📋 COPIÁ Y PEGÁ ESTE PROMPT EN EL CHAT DE TU IA (Antigravity / Claude Code):

"Actúa como mi asistente de Fine-Tuning bajo el Estándar Pedagógico 2030 de la UTN.
Vamos a realizar el laboratorio de la Clase 7:
1. Activa la skill 'finetune-assistant' y lee el manual 'CLASE_7_MANUAL_FINETUNING_QLORA_WHATSAPP.md'.
2. Verifica si disponemos de un archivo 'whatsapp_chat.txt' o genera un dataset sintético estructurado de 40 muestras en 'dataset_chatml.jsonl'.
3. Ejecuta la validación determinista con la herramienta MCP 'validate_chatml_dataset' y explícame las métricas de tokens y tiempo estimado de cómputo.
4. Prepárame el enlace al cuaderno 'colab_finetuning_unsloth_live.ipynb' optimizado para GPU Tesla T4 con Unsloth y guíame en la ejecución paso a paso."
```
