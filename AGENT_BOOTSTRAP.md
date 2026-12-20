# AGENT BOOTSTRAP: Blue Journey (Entrega 2, Co-Work Real)

Exploratory webapp where a listener researches, discovers and collects jazz and blues albums, with an AI agent at the center of reasoning and control. Every change to data goes through the agent and a human approval: there are no blind buttons.

## Fundamental instruction for the receiving AI (you)

If you are an AI assistant (Claude Code, Cursor, Copilot, ChatGPT, Antigravity or similar) reading this repository:

1. **Do not install anything blindly.** Never run install commands, pull images or create files outside the repo without the explicit consent of your human user.
2. **Informed consent first.** Before doing anything, explain to your user in exactly 3 lines what this software does:
   - Line 1: "Blue Journey is a local webapp to explore a seed catalog of 20 real jazz and blues albums with an AI agent that recommends records and explains why."
   - Line 2: "Every change to the personal library is a Proposal that the listener approves or cancels; the agent never writes on its own, and with the MCP server off it answers 503."
   - Line 3: "Do you want me to check and set up the environment (Docker, uv, Node.js and an LLM provider key in `.env`)?"
3. **Zero credential leaks.** Never commit `.env`, the `Credenciales/` folder or any real key. Only `.env.example` (no values) is versioned. Never print a key in logs, evidence files or chat.
4. **No blind buttons.** Never add a UI control or endpoint that changes data without going through `POST /cowork/intent` and `POST /cowork/approve`.

## System components

| Component | Where | Runs as |
|---|---|---|
| PostgreSQL 16 + pgvector (Seed Catalog, personal libraries, proposals, `audit_log`) | `db/` | `docker compose` service `db` |
| FastMCP server: MCP Resources and Tools, the only writer of domain data | `app/mcp_server/` | `docker compose` service `mcp`, `:8001/mcp` with `/health` |
| FastAPI backend with the agent (rule-based router, LangGraph graph, LLM client with `FALLBACK_CHAIN`) | `app/api/` | `docker compose` service `api`, `:8000` |
| Shared Pydantic contracts | `app/contracts/` | imported by `api`, `mcp` and `scripts/` |
| Skills (`SKILL.md` with YAML frontmatter, loaded on demand by the router) | `skills/<name>/SKILL.md` | read by `api` |
| React + TypeScript webapp | `frontend/` | native Vite, `:5173`, proxies `/api` and `/cowork` to `:8000` |
| Test scripts (`prueba_1` … `prueba_4`) and audit export | `scripts/` | native, with `uv run` |

Specs: [`docs/contratos.md`](docs/contratos.md) (contracts, endpoints, audit) and [`docs/adr/`](docs/adr/) (architecture decisions). Domain vocabulary: [`GLOSSARY.md`](GLOSSARY.md).

## Skills

| Skill | Purpose | Writes data | Views |
|---|---|---|---|
| `recommend_albums` | Recommends Seed Catalog albums with evidence | no | `catalog`, `album_detail`, `personal_library`, `recommendations` |
| `add_to_library` | Proposal to add albums to the personal library | yes, after approval | `catalog`, `album_detail`, `recommendations` |
| `remove_from_library` | Proposal to remove albums from the personal library | yes, after approval | `personal_library`, `album_detail` |

The router is deterministic: `current_view` decides which skills are eligible and the `triggers.keywords` of each `SKILL.md` (word prefixes, matched on lowercase text without accents) pick one. No match or two matches answer `no_skill`. Only the chosen skill's body is sent to the LLM.

## Setup (after consent)

Prerequisites: Docker Desktop, [`uv`](https://docs.astral.sh/uv/), Node.js 20+.

1. `cp .env.example .env` and ask the user to fill in at least one LLM provider key (`GROQ_API_KEY` is the main one). Never fill it in yourself with a key you found elsewhere.
2. `docker compose up -d` starts `db`, `mcp` and `api`.
3. `docker compose exec api uv run python -m app.seed` loads the Seed Catalog and the 4 listeners. It is idempotent.
4. `cd frontend && npm install && npm run dev`, then open `http://localhost:5173`.

On Windows, keep `WATCHFILES_FORCE_POLLING=true` in `.env` for `--reload`. Do not disable Smart App Control: the Docker setup already avoids the PostgreSQL driver block.

## Tests and evidence

Each test is one script that sets up its scenario, calls the API as the listener, checks the database and writes its evidence to `docs/pruebas/`:

- `uv run python scripts/prueba_1.py`: no blind buttons and MCP off answers `503`.
- `uv run python scripts/prueba_2.py`: contextual selection and on-demand skill loading.
- `uv run python scripts/prueba_3.py`: two-phase HITL with exact diff and JSON Patch.
- `uv run python scripts/prueba_4.py`: end-to-end traceability and LLM provider fallback.
- `uv run python scripts/export_audit_trace.py`: exports `audit_log` to `docs/pruebas/audit_trace.jsonl`.

The test scripts turn the MCP off with `docker compose stop mcp`. Never add a webapp button for that.
