# Caracterización musical a escala: fuentes de datos y herramientas

> **Nota (24/12/2026):** esta investigación es del 15/12/2026 y se conserva como se escribió. Respalda una línea futura que no está construida. Después, el equipo decidió que la caracterización a escala partiría del audio de discos digitalizados por el equipo, siempre que haya derecho a usarlos así, y no de AcousticBrainz ni MusicBrainz ([D-42 del registro de discrepancias](../entregas/entrega_2/DISCREPANCIAS.md)).

> **Pregunta (issue #22):** ¿qué dicen hoy las fuentes primarias sobre las herramientas y fuentes de datos para caracterizar música a escala? Para cada una: estado (activa, deprecada o cerrada), licencia o términos (¿uso académico o no comercial?, ¿atribución?), límites (rate limit, cobertura) y qué devuelve exactamente. Alimenta las decisiones de los issues #20 (cómo explica el informe el pipeline de 3 capas) y #21 (tags de mood de Last.fm en el seed).
>
> **Fecha de consulta de todas las fuentes:** 2026-12-15. Términos, límites y catálogos cambian seguido: antes de la entrega, volver a mirar las páginas de "Fuentes". Lo que no se pudo confirmar en una fuente primaria está marcado con **(no verificado)**. Esto no es asesoramiento legal: es un resumen de lo que dicen los textos.

## 1. Resumen rápido

- **Last.fm cambió sus términos de la API y ahora son mucho más restrictivos.** Para usar la API (salvo scrobbling) hace falta **una cuenta Pro activa**; el uso sin permiso queda limitado a "small, non-commercial, personal projects"; y **el uso académico o de investigación necesita consentimiento previo** de Last.fm (`partners [at] last [dot] fm`). Además: máximo 2 req/s de promedio y **50.000 requests por mes**, tope de **50 MB** de datos guardados, prohibido mantener una copia permanente y prohibido entrenar IA. [LFM-tos] La API sigue viva: responde `error 10` ("Invalid API key") a un request sin key válida. [LFM-live]
- **MusicBrainz:** datos núcleo en **CC0**, pero **tags, géneros asociados y ratings son "supplementary data" en CC BY-NC-SA 3.0** (sirven para uso académico no comercial, con atribución y compartir igual). 1 req/s por IP, con `User-Agent` identificable; volcado completo dos veces por semana. No hay lista oficial de moods: solo géneros. [MB-lic] [MB-db] [MB-rl] [MB-api]
- **Discogs:** los volcados mensuales son **CC0** completos. La API exige autenticación para `/releases/{id}` (comprobado hoy) y su ToU obliga a mostrar "Data provided by Discogs" con link y a no mostrar datos con más de 6 h de antigüedad. [DC-dump] [DC-tou] [DC-live]
- **AcousticBrainz:** dejó de aceptar datos en 2022, pero **el sitio y la API siguen respondiendo** y los **volcados del 2022-06-23 se pueden descargar** de `data.metabrainz.org`. Datos en **CC0**, indexados por MBID de grabación. MetaBrainz cerró el proyecto porque la calidad de los clasificadores de mood y género era baja. [AB-home] [AB-blog] [AB-dl] [AB-live]
- **Spotify Audio Features / Audio Analysis:** cerrados para apps nuevas desde el **2024-11-27**, sin reemplazo. En 2026 Spotify además endureció el modo desarrollo (Premium obligatorio, 5 usuarios) y su Developer Policy prohíbe analizar el contenido y usarlo con IA. [SP-2024] [SP-2026-02] [SP-2026-12] [SP-pol]
- **Essentia:** librería **AGPLv3**; modelos preentrenados de MTG en **CC BY-NC-SA 4.0** (sirven para un trabajo académico, con atribución y compartir igual). Incluye mood, danceability, géneros Discogs-EffNet (400 estilos), arousal/valence. [ES-lic] [ES-models]
- **Embeddings:** `laion/larger_clap_music` (CLAP para música) es **Apache-2.0**, proyecta texto y audio al mismo espacio de **512 dimensiones** → permite búsqueda texto↔audio. **MERT** es **CC BY-NC 4.0** y es solo de audio (no hay búsqueda por texto). [CLAP-hf] [CLAP-cfg] [MERT-95]
- **Modelos audio+lenguaje:** Qwen2-Audio-7B-Instruct (Apache-2.0), Qwen2.5-Omni-7B (Apache-2.0), Qwen2.5-Omni-3B (**Qwen Research License, no comercial**), Qwen3-Omni-30B-A3B-Captioner (Apache-2.0, ~32B, describe cualquier audio). LP-MusicCaps: repo **archivado** en 2025-10-27. Gemini acepta audio (32 tokens/s). [QW-2a] [QW-25o7] [QW-25o3] [QW-3cap] [LPMC] [GM-audio]
- **Audio de Deezer:** la API pública sigue devolviendo `preview` (MP3 de 30 s, URL firmada que expira). Pero **los términos de Deezer (actualizados 2026-10-27) prohíben usar el contenido con sistemas de IA o LLM, hacer minería de datos, crear una base propia y hacer copias locales**. Extraer embeddings de los previews de Deezer choca de frente con eso. [DZ-tou] [DZ-live]

## 2. Tabla comparativa

| Fuente / herramienta | Estado (2026-12-15) | Licencia / términos | Límites | Qué devuelve |
|---|---|---|---|---|
| **Last.fm API** | Activa [LFM-live] | Requiere cuenta Pro; uso personal no comercial; **académico requiere consentimiento previo**; atribución "powered by AudioScrobbler and Last.fm" + links; sin entrenar IA [LFM-tos] | 2 req/s promedio (ventana de 5 min) y 50.000 req/mes, sumando todas tus keys; máx. 3 keys; 50 MB guardados [LFM-tos] | `toptags` con `name`, `count` (0–100), `url` por álbum, pista o artista [LFM-album] [LFM-track] [LFM-artist] |
| **MusicBrainz** | Activa | Núcleo CC0; tags/géneros asociados/ratings CC BY-NC-SA 3.0 [MB-lic] [MB-db] | ~1 req/s por IP; `503` si se excede; `User-Agent` obligatorio [MB-rl] | Entidades + `inc=tags`, `inc=genres`, `inc=ratings` (con `count` de votos) [MB-api] |
| **Discogs** | Activa; API pide auth para releases [DC-live] | Volcados CC0 [DC-dump]; en la API solo parte de los campos se declaran CC0 [DC-tou] | 25 req/min sin auth (header observado) [DC-live]; 60/min con auth **(no verificado en la doc oficial)** | `genres` y `styles` por release y master (en los volcados XML) |
| **AcousticBrainz** | Sin nuevos datos desde 2022; sitio y API todavía responden [AB-home] [AB-live] | CC0 [AB-home] | ~10 req / 10 s por IP; bulk de hasta 25 MBIDs [AB-api] | Low-level (BPM, tonalidad, loudness, MFCC…) y high-level (18 clasificadores, incluidos 8 de mood) por MBID de grabación [AB-dl] [AB-live] |
| **Spotify Audio Features/Analysis** | Cerrados para apps nuevas desde 2024-11-27 [SP-2024] | Developer Policy: prohibido analizar contenido y usarlo para IA [SP-pol] | — | (Histórico) `valence`, `energy`, `danceability`, etc. [SP-af] |
| **Essentia** | Activa (repo con pushes en 2026-11) [ES-gh] | Librería AGPLv3; modelos CC BY-NC-SA 4.0 (licencia comercial a pedido) [ES-lic] [ES-models] | Local; corre en CPU | Clasificadores de mood, danceability, 400 estilos Discogs, arousal/valence [ES-models] |
| **CLAP (`larger_clap_music`)** | Disponible en HF | Apache-2.0 (checkpoint HF); repo LAION-CLAP en CC0-1.0 [CLAP-hf] [CLAP-gh] | ~776 MB de pesos fp32 [CLAP-tree] | Embedding de 512 dims para audio **y** texto [CLAP-cfg] |
| **MERT v1** | Disponible en HF | CC BY-NC 4.0 (95M y 330M) [MERT-95] [MERT-330] | 95M params, ~378 MB fp32 [MERT-tree] | Estados ocultos de 768 dims × 13 capas, solo audio [MERT-95] |
| **Qwen2-Audio / Qwen-Omni** | Disponibles en HF | Apache-2.0, salvo Qwen2.5-Omni-3B (Qwen Research, no comercial) [QW-2a] [QW-25o7] [QW-25o3] [QW-3cap] | 7B–32B params: necesitan GPU | Texto libre describiendo el audio |
| **LP-MusicCaps** | Repo archivado (2025-10-27) [LPMC] | Repo dice CC-BY-NC 4.0; la tarjeta HF dice MIT (contradicción) [LPMC] [LPMC-hf] | — | Captions de música |
| **Gemini API (audio)** | Activa | Términos de Google (no revisados en detalle) | Hasta 9,5 h por prompt; 32 tokens/s [GM-audio] | Texto; lista "emotion detection in speech and music" [GM-audio] |
| **Deezer API (`preview`)** | Activa; `preview` presente [DZ-live] | Solo uso privado no comercial; **prohibido IA/LLM, minería y copias locales** [DZ-tou] | Cuota no publicada en la doc consultada **(no verificado)** | Track con `preview` (MP3 30 s, URL firmada), `bpm`, `gain`, `isrc` [DZ-live] |

## 3. Last.fm

### 3.1 Qué devuelven `*.getTopTags`

- **`album.getTopTags`**: "Get the top tags for an album on Last.fm, ordered by popularity". Parámetros: `artist` y `album` (obligatorios salvo que se pase `mbid`), `mbid` (opcional, "the musicbrainz id for the album"), `autocorrect[0|1]`, `api_key`. **No requiere autenticación de usuario**, solo API key. [LFM-album]
- **`track.getTopTags`**: igual, con `track` + `artist` o `mbid` de la pista; "ordered by tag count". [LFM-track]
- **`artist.getTopTags`**: `artist` o `mbid` del artista. [LFM-artist]
- Cada `<tag>` trae `name`, `count` y `url`. La doc de `album.getTopTags` define el atributo: **`count`: "A weighted count of how often the tag was applied, with a maximum of 100"**. [LFM-album] En los ejemplos el primer tag vale 100 (`albums I own` = 100) y los demás valores menores (`pop` 97, `dance` 88). [LFM-album] [LFM-track] Que la escala sea **relativa al tag más usado de ese álbum** (y no absoluta entre álbumes) es una inferencia de los ejemplos: la doc no lo dice explícitamente **(no verificado)**. Consecuencia práctica: un `count` de 60 en un álbum con pocos oyentes y en uno muy popular no significan lo mismo.
- Formato: XML por defecto, JSON con `format=json`. Raíz de la API: `http://ws.audioscrobbler.com/2.0/`. Pide un `User-Agent` identificable. [LFM-intro]
- Los tags son texto libre de usuarios: mezclan género, mood y basura ("albums I own"). Hay que filtrar con una lista blanca de moods.

### 3.2 API key, términos y límites (ToS vigente al 2026-12-15) [LFM-tos]

- **Cuenta Pro obligatoria:** "If you wish to access and use the API and Last.fm Data, other than for scrobbling, then you are required to have an active Pro account" (encabezado y cláusula 2.2). Si la cuenta Pro vence, el derecho de uso termina en el acto.
- **Uso académico:** "If you wish to use the API or Last.fm Data for commercial purposes **or academic or research purposes**, you must contact us and get Last.fm's consent *before* using the API." El uso sin permiso es "specific to small, non-commercial, personal projects only".
- **API key:** se pide registrando una aplicación (cláusula 2.4); máximo **3 keys activas** por persona, prohibido rotar keys o cuentas. La página de alta (`/api/account/create`) requiere login y JavaScript, no se pudo ver su contenido.
- **Rate limit (4.4):** promedio máximo de **2 requests por segundo** en cualquier ventana móvil de 5 minutos y **50.000 requests por mes calendario**, sumando todas las keys, cuentas y apps propias. Hay que hacer backoff ante errores.
- **Almacenamiento (4.3.4):** "Reasonable Usage Cap" de **50 MB** en total en todo momento; solo caché temporal; "You must not keep or maintain a permanent or static copy as a substitute for continued API access"; prohibida la recolección sistemática.
- **IA (4.3.5):** prohibido usar la API o datos derivados para entrenar, ajustar o desarrollar modelos de IA o ML.
- **Atribución (2.5 y 4.2):** logo "powered by AudioScrobbler and Last.fm" con link, y links a la página de cada artista o álbum. Además: "You agree to only give public access to pages using Last.fm's web services that have been previously approved by Last.fm in writing."
- **Imágenes y audio (4.1, 5.1.8):** la licencia excluye imágenes, carátulas y audio, aunque la API devuelva links.
- La página no muestra fecha de última actualización (solo "© 2026"). **(no verificado)** desde cuándo rige la exigencia de cuenta Pro.

### 3.3 Cobertura

La doc no publica cifras de cobertura de tags por álbum **(no verificado)**. Es esperable que discos populares de jazz y blues tengan tags y que ediciones oscuras no tengan ninguno: hay que medirlo sobre el seed real.

## 4. MusicBrainz

- **Licencias:** "The core data of the database is licensed under the CC0". El núcleo incluye artistas, releases, release groups, grabaciones, obras, relaciones, URLs y **géneros como entidades** (nombre, alias, MBID). Los **tags (incluidas las asociaciones de género), ratings y anotaciones** son "supplementary data" bajo **CC BY-NC-SA 3.0**. [MB-lic] [MB-db] Para un trabajo académico no comercial se pueden usar, citando a MusicBrainz y compartiendo derivados bajo la misma licencia.
- **Rate limit:** "(on average) 1 request per second" por IP; si se excede, "all your requests will be declined (http 503)". `User-Agent` obligatorio con nombre de la app, versión y contacto. [MB-rl]
- **Volcados:** snapshot completo **dos veces por semana**, separado por licencia; también hay Live Data Feed (replicación, CC BY-NC-SA). [MB-db]
- **Tags y géneros en la API:** `inc=tags`, `inc=genres`, `inc=ratings` (y `user-*` con autenticación). "Since genres are tags, all the genres are also served with inc=tags". [MB-api] Los géneros salen de una lista curada en `musicbrainz.org/genres`; son tags que coinciden con esa lista. [MB-genre]
- **Moods:** ni la doc de géneros ni la de la API definen moods: la doc de la API solo menciona "maybe you want moods" como ejemplo de usar tags que no son género. [MB-api] [MB-genre] Hay un borrador en la wiki sobre codificar moods como se hizo con géneros, visto solo en un resultado de búsqueda **(no verificado)**. [MB-wiki]
- **Valor para el proyecto:** el MBID es la clave que une MusicBrainz, AcousticBrainz y Last.fm (`mbid` en `getTopTags`). Las relaciones (músicos, sellos, productores) en CC0 son la materia prima natural del grafo de conocimiento.

## 5. Discogs

- **Volcados:** "monthly dumps of Discogs Release, Artist, Label, and Master Release data" en XML, bajo "CC0 No Rights Reserved". Hay carpetas de 2008 a 2026. [DC-dump]
- **API ToU (última actualización 2025-05-27):** separa **CC0 Data** (títulos, notas, fechas, formato, tracklists, identificadores, créditos, versiones, links; nombres de artistas y sellos) y **Restricted Data** (datos de usuarios, marketplace, imágenes). La lista CC0 de la ToU **no menciona explícitamente `genres` ni `styles`**, aunque sí están en los volcados CC0. [DC-tou] [DC-dump]
  - Obligaciones: mostrar "This application uses Discogs' API but is not affiliated with, sponsored or endorsed by Discogs. 'Discogs' is a trademark of Zink Media, LLC." y "Data provided by Discogs." con link a la página de origen (sin `nofollow`).
  - No mostrar contenido con más de **6 horas** de desfase respecto del sitio y no cachear más de lo necesario.
- **Rate limit:** la página `discogs.com/developers` devolvió `403` al consultarla. Un request sin autenticación devolvió `x-discogs-ratelimit: 25` y **`401 "You must authenticate to access this resource."`** en `/releases/249504`. [DC-live] La cifra de 60/min autenticado aparece en mirrors de la doc oficial, no en la fuente primaria **(no verificado)**.
- **Géneros y estilos:** Discogs tiene una taxonomía de géneros amplios (p. ej. Jazz, Blues) y estilos finos (p. ej. Hard Bop, Modal, Chicago Blues). Es la misma taxonomía de los 400 estilos del modelo `genre_discogs400` de Essentia (§8).
- **Conclusión:** para el proyecto conviene **usar el volcado CC0**, no la API: evita la regla de 6 horas y el requisito de autenticación.

## 6. AcousticBrainz

- **Cierre:** anuncio de MetaBrainz del 2022-02-16: dejar de aceptar envíos en aproximadamente un mes, publicar un volcado completo y cerrar el sitio a principios de 2023. Motivo: "the data simply isn't of high enough quality to be useful for much at all". BPM erróneo en muchas grabaciones, sin valores de confianza; modelos de género y mood con resultados pobres; resolución insuficiente para deep learning. [AB-blog]
- **Estado real hoy:** el sitio dice "In 2022, the decision was made to stop collecting data" y "For now, the website and its API will continue to be available". Lo comprobamos: `/api/v1/<mbid>/high-level` respondió `200` el 2026-12-15. [AB-home] [AB-live]
- **Licencia:** "All of the data contained in AcousticBrainz is licensed under the CC0 license". [AB-home]
- **Volcados (fecha 2022-06-23), en `data.metabrainz.org/pub/musicbrainz/acousticbrainz/dumps/`:** [AB-dl] [AB-live]
  - `acousticbrainz-highlevel-json-20220623` y `acousticbrainz-lowlevel-json-20220623`: 30 archivos zstd de 1 millón de JSON cada uno; **29.460.584 envíos** en total.
  - `acousticbrainz-lowlevel-features-20220623`: 3 CSV (lowlevel: `average_loudness`, `dynamic_complexity`, MFCC; rhythm: `bpm`, picos del histograma, `danceability`, `onset_rate`; tonal: `key_key`, `key_scale`, afinación).
  - `acousticbrainz-sample-json-20220623`: muestra de 100.000 items.
  - Los volcados deduplicados (uno por MBID, unos 7 millones) figuraban como pendientes.
- **Clasificadores high-level** (comprobado en una respuesta real): `danceability`, `gender`, `genre_dortmund`, `genre_electronic`, `genre_rosamerica`, `genre_tzanetakis`, `ismir04_rhythm`, `mood_acoustic`, `mood_aggressive`, `mood_electronic`, `mood_happy`, `mood_party`, `mood_relaxed`, `mood_sad`, `moods_mirex`, `timbre`, `tonal_atonal`, `voice_instrumental`. Cada uno trae `value`, `probability` y la distribución `all`. [AB-live]
- **Cruce por MBID:** las claves son **MBIDs de grabación** (no de release). Ruta `tipo/mb/i/mbid-n.json`, donde `n` es el offset del envío (puede haber varios por MBID; el 0 siempre existe). API: `/api/v1/<mbid>/high-level?n=0`, bulk `/api/v1/high-level?recording_ids=mbid1;mbid2` (hasta 25), rate limit típico de 10 req/10 s por IP, `429` al excederse. [AB-dl] [AB-api] Para un álbum: release (MusicBrainz) → grabaciones → AcousticBrainz → agregar por álbum.

## 7. Spotify Web API: Audio Features y Audio Analysis

- **Deprecación (2024-11-27, efectiva ese día):** "new Web API use cases will no longer be able to access or use" Related Artists, Recommendations, **Audio Features**, **Audio Analysis**, Featured Playlists, Category's Playlists, previews de 30 s en respuestas multi-get y playlists editoriales/algorítmicas. Afecta a las apps nuevas y a las de modo desarrollo sin pedido de extensión pendiente; las apps con extended mode existente no se ven afectadas. **No se ofrece reemplazo.** [SP-2024]
- La referencia de `get-audio-features` sigue publicada, marcada "Deprecated" (campos `acousticness`, `danceability`, `energy`, `valence`, `tempo`, etc.). [SP-af]
- **2026:** desde el 2026-02-11 el modo desarrollo exige Premium, 5 usuarios autorizados y un conjunto reducido de endpoints. [SP-2026-02] El 2026-12-08 el modo desarrollo pasó a llamarse "Personal Tier" (hasta 5 usuarios) y el extended quota pasó a "Business Tier" (requiere verificación KYB). Nuevos Developer Terms y Policy, efectivos el 2027-01-07. [SP-2026-12]
- **Developer Policy (efectiva 2027-01-07):** III.13 "Do not analyze the Spotify Content or the Spotify Service for any purpose"; III.14 prohíbe usar contenido de Spotify para entrenar o alimentar modelos de IA/ML; V.2.2 los previews solo pueden usarse "to promote the underlying content". [SP-pol]
- **Conclusión:** Spotify no sirve como fuente de rasgos de audio para este proyecto.

## 8. Essentia

- **Librería:** "Affero GPLv3, for non-commercial applications"; licencia comercial a pedido de MTG-UPF. El repo de GitHub declara AGPL-3.0 y tuvo actividad en 2026-11. [ES-lic] [ES-gh] La AGPL obliga a publicar el código si se ofrece como servicio en red; para un trabajo académico con repo público no es un problema.
- **Modelos preentrenados:** "All the models created by the MTG are licensed under CC BY-NC-SA 4.0", "also available under proprietary license upon request"; cada modelo tiene su propio archivo LICENSE. [ES-models] Uso académico: sí, con atribución y compartir igual.
- **Modelos útiles** (la mayoría son "cabezas" sobre el embedding `discogs-effnet-bs64`): [ES-models]
  - `genre_discogs400-discogs-effnet`: 400 estilos de la taxonomía Discogs (incluye estilos de jazz y blues).
  - `mood_happy`, `mood_sad`, `mood_relaxed`, `mood_aggressive`, `mood_party` (variantes Discogs-EffNet).
  - `danceability-discogs-effnet`, `mtg_jamendo_moodtheme-discogs-effnet`, `approachability_*`, `engagement_*`.
  - Arousal/valence por regresión (escala 1–9): `deam-msd-musicnn`, `emomusic-msd-musicnn`, `muse-msd-musicnn`.
- Entrada: audio a **16 kHz** en los ejemplos. La página no da la dimensión de los embeddings **(no verificado)**.
- **Requisito práctico:** Essentia necesita el audio. Su utilidad depende de tener una fuente de audio con términos que permitan analizarlo (§11).

## 9. Embeddings de audio: CLAP y MERT

### 9.1 CLAP

- **Repo LAION-CLAP:** licencia **CC0-1.0**. Checkpoints de música: `music_audioset_epoch_15_esc_90.14.pt`, `music_speech_epoch_15_esc_89.25.pt`, `music_speech_audioset_epoch_15_esc_89.98.pt`. Audio a **48 kHz**. Se evalúa en retrieval texto→audio y audio→texto (AudioCaps, Clotho). Los autores no publican el dataset de entrenamiento "due to copyright reasons" y no indican una licencia separada para los checkpoints **(no verificado)**. [CLAP-gh]
- **`laion/larger_clap_music` en Hugging Face:** **Apache-2.0**, entrenado específicamente en música, uso declarado "zero shot audio classification or extracting audio and/or textual features" con `ClapModel` de `transformers`. [CLAP-hf] El `config.json` declara `projection_dim: 512`: **texto y audio caen en el mismo espacio de 512 dims**, que es lo que permite buscar "saxo melancólico de noche" contra embeddings de audio en pgvector. [CLAP-cfg]
- **Hardware:** pesos de ~776 MB en fp32 (≈190M parámetros, estimación propia a partir del tamaño). [CLAP-tree] Para inferencia sobre clips de 30 s alcanza una CPU de laptop, más lento que con GPU **(estimación propia, no medida)**.

### 9.2 MERT

- **`m-a-p/MERT-v1-95M`:** **CC BY-NC 4.0**, ~95M parámetros, audio a **24 kHz**, 12 capas transformer de 768 dims (13 estados ocultos con el de entrada). Se recomienda elegir la capa empíricamente y promediar en el tiempo para tareas a nivel de pieza. Entrenado con ~20K horas. [MERT-95] Pesos de ~378 MB. [MERT-tree]
- **`m-a-p/MERT-v1-330M`:** también **CC BY-NC 4.0** (hasta 160K horas de entrenamiento). [MERT-330] [MERT-95]
- **Solo audio:** no hay encoder de texto, así que **no sirve para búsqueda texto→audio**. Sirve para similitud audio↔audio y como entrada de clasificadores.

## 10. Modelos audio + lenguaje que describen música

| Modelo | Licencia | Tamaño | Notas |
|---|---|---|---|
| `Qwen/Qwen2-Audio-7B-Instruct` | Apache-2.0 [QW-2a] | ~8,4B params | Audio + texto → texto |
| `Qwen/Qwen2.5-Omni-7B` | Apache-2.0 (`license: other`, `license_name: apache-2.0`) [QW-25o7] | ~10,7B | Multimodal |
| `Qwen/Qwen2.5-Omni-3B` | **Qwen Research License**: "FOR NON-COMMERCIAL PURPOSES ONLY" [QW-25o3] | ~5,5B | Académico sí; comercial no |
| `Qwen/Qwen3-Omni-30B-A3B-Captioner` | Apache-2.0 [QW-3cap] | 32B (MoE, 3B activos) | Captions detallados de cualquier audio, incluida música; recomienda clips de **30 s o menos**; sin tabla de memoria publicada |
| LP-MusicCaps | Repo: "CC-BY-NC 4.0"; tarjeta HF: MIT [LPMC] [LPMC-hf] | — | **Repo archivado el 2025-10-27** |
| Gemini API (audio) | Términos de Google | — | WAV/MP3/FLAC/OGG…, hasta 9,5 h por prompt, **32 tokens/s** de audio; lista "emotion detection in speech and music"; ejemplos con `gemini-4-hydrogen` [GM-audio] |

- Todos los Qwen de 7B o más necesitan GPU con bastante VRAM; ninguna tarjeta consultada publica un mínimo concreto **(no verificado)**.
- Mandar previews de Deezer o Spotify a Gemini (o a cualquier LLM) está prohibido por los términos de esas plataformas (§7 y §11).

## 11. Acceso al audio: previews de 30 s

- **Deezer API:** sigue exponiendo `preview`. Comprobado el 2026-12-15 con `GET https://api.deezer.com/track/3135556`: `preview` es un MP3 en `cdnt-preview.dzcdn.net` con **URL firmada (`hdnea=exp=…`) que vence en minutos** (unos 18 en la prueba), más `bpm`, `gain` e `isrc`. No hizo falta token. [DZ-live] Las guidelines confirman que la API da "30s. extract" a usuarios sin login, free y premium. [DZ-guide]
- **Términos de Deezer (última actualización 2026-10-27):** [DZ-tou]
  - Solo uso "private, personal and non-commercial".
  - III.3: el acceso a grabaciones (extractos o completas) "is only authorised through the Deezer Widget".
  - III.4: "not authorised to extract Content in order to make a separate database" ni "make any local copy".
  - **III.8 "No AI training or use":** prohibido usar contenido "in connection with any artificial intelligence systems or large language models (including, without limitation, using Content as input or as AI training material)" y prohibida la minería de texto y datos (art. L122-5-3 del Código de Propiedad Intelectual francés).
  - III.10: prohibido crear obras derivadas del contenido.
  - **Conclusión:** descargar previews de Deezer para calcular embeddings CLAP/MERT o pasarlos por Essentia o un LLM **viola los términos**. Mostrar el widget de Deezer en la UI sí está permitido.
- **Cuota de Deezer:** la doc consultada no publica cifras; "50 requests / 5 segundos" aparece solo en fuentes de terceros **(no verificado)**.
- **Spotify:** previews restringidos desde 2024-11 y la Developer Policy prohíbe analizar el contenido y usarlo con IA (§7). [SP-2024] [SP-pol]
- **Last.fm:** su licencia excluye explícitamente audio e imágenes. [LFM-tos]
- **Alternativas legales para la capa de audio** (a confirmar caso por caso): AcousticBrainz (rasgos ya calculados, CC0); audio con licencia abierta (p. ej. colecciones de dominio público o Creative Commons) para una demo de embeddings; o audio que el equipo posea. **(no verificado)**: no revisamos los términos de catálogos alternativos.

## 12. Implicancias para las decisiones

### (a) Issue #20: cómo explica el informe el pipeline de 3 capas para un catálogo grande de tamaño incierto

1. **Capa 1, tags estructurados → SQL.** Fuentes con licencia limpia y descarga masiva: **volcados de MusicBrainz** (núcleo CC0; tags/géneros CC BY-NC-SA, válido para uso académico con atribución) y **volcados CC0 de Discogs** (géneros y estilos). Ambos escalan a millones de items sin tocar rate limits, que es el argumento para un catálogo de tamaño incierto. Last.fm no sirve como fuente masiva: 50.000 req/mes y prohibición de copia permanente.
2. **Capa 2, embeddings de audio → pgvector.** CLAP (`larger_clap_music`, Apache-2.0, 512 dims, texto↔audio) es el candidato natural, porque permite consultas en lenguaje natural. MERT queda como alternativa solo audio↔audio y es no comercial. **El cuello de botella no es el modelo sino el audio:** Deezer y Spotify prohíben usar sus previews con IA. El informe tiene que decirlo y proponer: (i) a escala, **rasgos precalculados de AcousticBrainz** por MBID (CC0, ~29 M envíos, sin audio nuevo desde 2022, con calidad discutida por los propios autores); (ii) para la demo, embeddings sobre audio con licencia propia o abierta. Essentia (modelos CC BY-NC-SA) sirve para pasar de audio a mood y estilo cuando haya audio legal.
3. **Capa 3, relaciones → grafo de conocimiento.** Relaciones de MusicBrainz (músicos, sellos, grabaciones, obras) en CC0, con el MBID como clave común que también une AcousticBrainz y Last.fm.
4. **Para el informe:** citar el cierre de AcousticBrainz y la deprecación de Spotify Audio Features como evidencia de que los rasgos de audio "listos" son frágiles. Esto justifica separar capas y tolerar que la capa 2 esté incompleta (cobertura parcial por MBID).

### (b) Issue #21: tags de mood de Last.fm en el seed

1. **Licencia:** con el ToS vigente, usar la API exige **cuenta Pro** y, para un trabajo académico, **consentimiento previo por escrito** de Last.fm. Además, **guardar los tags en un seed versionado en Git choca con 4.3.4** (prohibida la copia permanente o estática, solo caché temporal, tope de 50 MB) y con la prohibición de recolección sistemática. Recomendación: **no meter tags de Last.fm en el seed** sin el permiso de `partners@last.fm`. Si se consigue, documentarlo en un ADR y cumplir la atribución (logo y links).
2. **Rate limit:** 2 req/s de promedio y **50.000 req/mes** en total. Un seed de cientos de álbumes entra holgado; un catálogo grande, no.
3. **Cobertura:** no hay cifras oficiales; los discos oscuros pueden no tener tags. Hay que medirla y registrar `NULL` (sin dato), no inventar mood.
4. **Cómo funciona `count`:** "weighted count of how often the tag was applied, with a maximum of 100", ordenado por popularidad. Los ejemplos sugieren que el tag top de cada álbum vale 100 (escala relativa por álbum, **no verificado**). Usarlo como peso relativo dentro del álbum (p. ej. umbral ≥ 10–20 sobre una lista blanca de moods), no para comparar entre álbumes.
5. **Alternativas para el mood del seed con licencia más simple:** tags de **MusicBrainz** (CC BY-NC-SA, válidos para uso académico, aunque casi no hay tags de mood), clasificadores `mood_*` de **AcousticBrainz** por MBID de grabación (CC0, agregados por álbum) o mood curado a mano por el equipo para el seed chico.

## 13. Abierto / no verificado

- **Last.fm:** desde qué fecha rige la cuenta Pro obligatoria (la página no tiene fecha); si la escala de `count` es relativa al tag top de cada álbum; cobertura real de tags en jazz y blues; contenido de la página de alta de API key (requiere login y JS).
- **Discogs:** página oficial `discogs.com/developers` devolvió `403`; el límite de 60/min autenticado sale de mirrors. Si `genres` y `styles` en la API cuentan como CC0 (la ToU no los nombra; los volcados sí son CC0).
- **MusicBrainz:** estado del borrador de moods en la wiki (visto solo en buscador).
- **AcousticBrainz:** hasta cuándo seguirán vivos el sitio y la API ("for now"); si salieron los volcados deduplicados.
- **Essentia:** dimensión de los embeddings Discogs-EffNet (no figura en la parte leída de la página de modelos).
- **CLAP:** licencia explícita de los checkpoints `.pt` del repo LAION (el repo es CC0, el checkpoint HF es Apache-2.0); tiempos reales en CPU.
- **Modelos Qwen:** VRAM mínima; calidad real describiendo jazz y blues.
- **LP-MusicCaps:** contradicción de licencia entre el repo (CC-BY-NC 4.0) y la tarjeta HF (MIT).
- **Deezer:** cuota oficial de requests.
- **Gemini:** términos de uso del audio enviado y límites del plan gratuito no revisados.
- **Fuentes alternativas de audio con licencia abierta:** no investigadas en este ticket.

## Fuentes (consultadas el 2026-12-15)

- [LFM-tos] Last.fm, API Terms of Service: https://www.last.fm/api/tos
- [LFM-intro] Last.fm, API Introduction: https://www.last.fm/api/intro
- [LFM-album] Last.fm, `album.getTopTags`: https://www.last.fm/api/show/album.getTopTags
- [LFM-track] Last.fm, `track.getTopTags`: https://www.last.fm/api/show/track.getTopTags
- [LFM-artist] Last.fm, `artist.getTopTags`: https://www.last.fm/api/show/artist.getTopTags
- [LFM-live] Prueba propia: `GET https://ws.audioscrobbler.com/2.0/?method=album.gettoptags&...&api_key=invalid&format=json` → `{"message":"Invalid API key - You must be granted a valid key by last.fm","error":10}`
- [MB-lic] MusicBrainz, Data License: https://musicbrainz.org/doc/About/Data_License
- [MB-db] MusicBrainz, Database (core vs supplementary, dumps): https://musicbrainz.org/doc/MusicBrainz_Database
- [MB-rl] MusicBrainz, API Rate Limiting: https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting
- [MB-api] MusicBrainz, API: https://musicbrainz.org/doc/MusicBrainz_API
- [MB-genre] MusicBrainz, Genre: https://musicbrainz.org/doc/Genre
- [MB-wiki] MusicBrainz wiki, Draft: Folksonomy tagging standards (solo visto en buscador): https://wiki.musicbrainz.org/Draft:Folksonomy_tagging_standards
- [DC-dump] Discogs, Data dumps: https://data.discogs.com/
- [DC-tou] Discogs, API Terms of Use: https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use
- [DC-live] Prueba propia: `GET https://api.discogs.com/` y `GET https://api.discogs.com/releases/249504` sin auth → `401`, header `x-discogs-ratelimit: 25`. Doc oficial (devolvió `403`): https://www.discogs.com/developers
- [AB-home] AcousticBrainz, home: https://acousticbrainz.org/
- [AB-blog] MetaBrainz blog, "AcousticBrainz: Making a hard decision to end the project" (2022-02-16): https://blog.metabrainz.org/2022/02/16/acousticbrainz-making-a-hard-decision-to-end-the-project/
- [AB-dl] AcousticBrainz, Download: https://acousticbrainz.org/download
- [AB-api] AcousticBrainz, API docs: https://acousticbrainz.readthedocs.io/api.html
- [AB-live] Prueba propia: `GET https://acousticbrainz.org/api/v1/96685213-a25c-4678-9a13-abd9ec81cf35/high-level` → `200`; índice de volcados: https://data.metabrainz.org/pub/musicbrainz/acousticbrainz/dumps/
- [SP-2024] Spotify, "Introducing some changes to our Web API" (2024-11-27): https://developer.spotify.com/blog/2024-11-27-changes-to-the-web-api
- [SP-af] Spotify, Get Track's Audio Features (Deprecated): https://developer.spotify.com/documentation/web-api/reference/get-audio-features
- [SP-2026-02] Spotify, "Update on Developer Access and Platform Security" (2026-02-06): https://developer.spotify.com/blog/2026-02-06-update-on-developer-access-and-platform-security
- [SP-2026-12] Spotify, "Updates to Spotify for Developers" (2026-12-08): https://developer.spotify.com/blog/2026-12-08-updates-to-spotify-for-developers
- [SP-pol] Spotify, Developer Policy: https://developer.spotify.com/policy
- [ES-lic] Essentia, Licensing information: https://essentia.upf.edu/licensing_information.html
- [ES-models] Essentia, Models: https://essentia.upf.edu/models.html
- [ES-gh] MTG/essentia en GitHub (licencia AGPL-3.0): https://github.com/MTG/essentia
- [CLAP-gh] LAION-AI/CLAP: https://github.com/LAION-AI/CLAP
- [CLAP-hf] `laion/larger_clap_music`: https://huggingface.co/laion/larger_clap_music
- [CLAP-cfg] `config.json` (`projection_dim: 512`): https://huggingface.co/laion/larger_clap_music/blob/main/config.json
- [CLAP-tree] Archivos del modelo (`pytorch_model.bin` 776.444.665 bytes): https://huggingface.co/laion/larger_clap_music/tree/main
- [MERT-95] `m-a-p/MERT-v1-95M`: https://huggingface.co/m-a-p/MERT-v1-95M
- [MERT-330] `m-a-p/MERT-v1-330M`: https://huggingface.co/m-a-p/MERT-v1-330M
- [MERT-tree] Archivos de MERT-v1-95M (`pytorch_model.bin` 377.552.987 bytes): https://huggingface.co/m-a-p/MERT-v1-95M/tree/main
- [QW-2a] `Qwen/Qwen2-Audio-7B-Instruct`: https://huggingface.co/Qwen/Qwen2-Audio-7B-Instruct
- [QW-25o7] `Qwen/Qwen2.5-Omni-7B` y su LICENSE: https://huggingface.co/Qwen/Qwen2.5-Omni-7B
- [QW-25o3] `Qwen/Qwen2.5-Omni-3B`, LICENSE (Qwen Research License Agreement): https://huggingface.co/Qwen/Qwen2.5-Omni-3B/blob/main/LICENSE
- [QW-3cap] `Qwen/Qwen3-Omni-30B-A3B-Captioner`: https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Captioner
- [LPMC] seungheondoh/lp-music-caps (archivado): https://github.com/seungheondoh/lp-music-caps
- [LPMC-hf] `seungheondoh/lp-music-caps` en HF (metadato `license: mit`): https://huggingface.co/seungheondoh/lp-music-caps
- [GM-audio] Google AI Studio / Gemini API, Audio understanding: https://aistudio.google.com/docs/audio
- [DZ-tou] Deezer for Developers, Terms of use (actualizados 2026-10-27): https://developers.deezer.com/termsofuse
- [DZ-guide] Deezer for Developers, Guidelines: https://developers.deezer.com/guidelines
- [DZ-live] Prueba propia: `GET https://api.deezer.com/track/3135556` → `200` con `preview` (URL firmada con `exp`), `bpm`, `gain`, `isrc`
