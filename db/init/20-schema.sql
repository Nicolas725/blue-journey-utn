-- Esquema de Blue Journey: 10 tablas en `public` y el schema `langgraph` para los checkpoints del agente.
-- Lo ejecutan el contenedor `db` al crear el volumen y la suite de tests sobre su propia base.

-- ---------- Catálogo semilla: solo lectura en runtime ----------

CREATE TABLE albums (
    id                  TEXT PRIMARY KEY,
    title               TEXT NOT NULL,
    year                INTEGER NOT NULL,
    label               TEXT NOT NULL,
    studio_or_session   TEXT,
    documentary_summary TEXT NOT NULL,
    tracks              JSONB NOT NULL DEFAULT '[]',
    cover_url           TEXT,
    mbid                UUID UNIQUE,
    source_url          TEXT NOT NULL,
    source_license      TEXT NOT NULL DEFAULT 'CC0-1.0'
);

CREATE TABLE musicians (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    main_instrument TEXT,
    country         TEXT,
    mbid            UUID UNIQUE
);

CREATE TABLE album_musicians (
    album_id     TEXT NOT NULL REFERENCES albums (id),
    musician_id  TEXT NOT NULL REFERENCES musicians (id),
    role         TEXT NOT NULL CHECK (role IN ('leader', 'sideman', 'producer')),
    instrument   TEXT NOT NULL,
    session_date TEXT,
    PRIMARY KEY (album_id, musician_id, role, instrument)
);

CREATE TABLE styles (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    family      TEXT NOT NULL CHECK (family IN ('jazz', 'blues', 'bridge')),
    description TEXT
);

CREATE TABLE album_styles (
    album_id TEXT NOT NULL REFERENCES albums (id),
    style_id TEXT NOT NULL REFERENCES styles (id),
    is_main  BOOLEAN NOT NULL DEFAULT false,
    PRIMARY KEY (album_id, style_id)
);

-- De este estilo sale la `family` del álbum: no puede haber dos.
CREATE UNIQUE INDEX album_styles_one_main ON album_styles (album_id) WHERE is_main;

CREATE TABLE album_relations (
    id                      SERIAL PRIMARY KEY,
    source_album_id         TEXT NOT NULL REFERENCES albums (id),
    target_album_id         TEXT NOT NULL REFERENCES albums (id),
    type                    TEXT NOT NULL
        CHECK (type IN ('influence', 'stylistic_bridge', 'same_scene', 'musical_response')),
    documentary_explanation TEXT NOT NULL,
    source_url              TEXT NOT NULL,
    UNIQUE (source_album_id, target_album_id, type)
);

-- ---------- Dominio operativo ----------

CREATE TABLE listeners (
    id           TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    level        TEXT NOT NULL CHECK (level IN ('beginner', 'intermediate')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE proposals (
    id               TEXT PRIMARY KEY CHECK (id ~ '^HITL-[0-9A-F]{8}$'),
    listener_id      TEXT NOT NULL REFERENCES listeners (id),
    operation_type   TEXT NOT NULL CHECK (operation_type IN ('add_to_library', 'remove_from_library')),
    status           TEXT NOT NULL DEFAULT 'AWAITING_HUMAN_APPROVAL'
        CHECK (status IN ('AWAITING_HUMAN_APPROVAL', 'APPROVED', 'COMMITTED', 'CANCELLED_BY_HUMAN')),
    proposed_payload JSONB NOT NULL,
    current_value    JSONB NOT NULL,
    proposed_value   JSONB NOT NULL,
    json_patch       JSONB NOT NULL,
    human_summary    TEXT NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at      TIMESTAMPTZ,
    reviewed_by      TEXT,
    trace_id         UUID NOT NULL,
    skill            TEXT NOT NULL,
    skill_version    TEXT NOT NULL,
    selected_ids     TEXT[] NOT NULL
);

CREATE TABLE personal_library (
    listener_id   TEXT NOT NULL REFERENCES listeners (id),
    album_id      TEXT NOT NULL REFERENCES albums (id),
    -- NULL solo en los discos que precarga el seed.
    proposal_id   TEXT REFERENCES proposals (id),
    listener_note TEXT,
    added_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (listener_id, album_id)
);

-- Sin claves foráneas: la auditoría sobrevive a lo que describe (las pruebas borran `proposals`, no `audit_log`).
CREATE TABLE audit_log (
    id          BIGSERIAL PRIMARY KEY,
    trace_id    UUID NOT NULL,
    -- La hora real de cada evento, aunque varios se registren en la misma transacción.
    ts          TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    listener_id TEXT,
    stage       TEXT NOT NULL,
    skill       TEXT,
    mcp_tool    TEXT,
    proposal_id TEXT,
    reviewed_by TEXT,
    detail      JSONB NOT NULL DEFAULT '{}'
);

-- ---------- Checkpoints de LangGraph (las tablas las crea AsyncPostgresSaver.setup()) ----------

CREATE SCHEMA langgraph;
