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
| PostgreSQL 16 (Seed Catalog, personal libraries, proposals, `audit_log`). The image ships pgvector, but the prototype does not use it | `db/` | `docker compose` service `db` |
| FastMCP server: MCP Resources and Tools, the only writer of domain data | `app/mcp_server/` | `docker compose` service `mcp`, `:8001/mcp` with `/health` |
| FastAPI backend: HTTP endpoints, rule-based skill router, MCP client | `app/api/` | `docker compose` service `api`, `:8000` |
| Agent: LangGraph graph, output validator, LLM client with `FALLBACK_CHAIN`, Hard Stops | `app/agent/` | inside the `api` service |
| Shared Pydantic contracts | `app/contracts/` | imported by `api`, `mcp` and `scripts/` |
| Skills (`SKILL.md` with YAML frontmatter, loaded on demand by the router) | `skills/<name>/SKILL.md` | read by `api` |
| React + TypeScript webapp | `frontend/` | native Vite, `:5173`, proxies `/api` and `/cowork` to `:8000` |
| Proof scripts (`proof_1` … `proof_4`), `run_all_proofs.py` and audit export | `scripts/` | native, with `uv run` |

Specs: [`docs/contratos.md`](docs/contratos.md) (contracts, endpoints, audit) and [`docs/adr/`](docs/adr/) (architecture decisions). Domain vocabulary: [`GLOSSARY.md`](GLOSSARY.md).

## Skills

| Skill | Purpose | Writes data | Views |
|---|---|---|---|
| `recommend_albums` | Recommends Seed Catalog albums with evidence | no | `catalog`, `album_detail`, `personal_library`, `recommendations` |
| `add_to_library` | Proposal to add albums to the personal library | yes, after approval | `catalog`, `album_detail`, `recommendations` |
| `remove_from_library` | Proposal to remove albums from the personal library | yes, after approval | `personal_library`, `album_detail` |

The router is deterministic: `current_view` decides which skills are eligible and the `triggers.keywords` of each `SKILL.md` (word prefixes, matched on lowercase text without accents) pick one. No match, or two or more matches, answer `no_skill`. Only the chosen skill's body is sent to the LLM.

## Setup (after consent)

Prerequisites: Docker Desktop (running), [`uv`](https://docs.astral.sh/uv/), Node.js 22.13+. The commands are the same in PowerShell, Git Bash, Linux and macOS. Run them from the repo root unless stated otherwise.

1. `cp .env.example .env` and ask the user to fill in at least one LLM provider key (`GROQ_API_KEY` is the main one). Running the proofs needs both `GROQ_API_KEY` and `OPENROUTER_API_KEY`. Never fill it in yourself with a key you found elsewhere.
2. `docker compose up -d --wait` starts `db`, `mcp` and `api`, and returns once they are healthy.
3. `docker compose exec api uv run python -m app.seed` loads the Seed Catalog and the 4 listeners. It is idempotent, and never changes the personal library of a listener that already exists.
4. In `frontend/`, run `npm install` and then `npm run dev`. It keeps running in that terminal. Open `http://localhost:5173`.

The stack also starts with no `.env`, but every turn that needs the model answers `503 llm_unavailable`. Host ports and project name are overridable with `API_PORT`, `MCP_PORT`, `DB_PORT`, `WEB_PORT` and `COMPOSE_PROJECT_NAME`. After a change in `db/init/`, recreate the database with `docker compose down -v` (it deletes local data).

On Windows, keep `WATCHFILES_FORCE_POLLING=true` (the default) for `--reload`. Do not disable Smart App Control: the Docker setup already avoids the PostgreSQL driver block.

## Tests and evidence

- Backend suite: `docker compose run --rm --build tests` (real PostgreSQL and MCP, on its own `blue_journey_test` database).
- Frontend suite: `npm test` in `frontend/`, after `npm install`.

The proofs need the stack up, the seed loaded and two real keys in `.env`, `GROQ_API_KEY` and `OPENROUTER_API_KEY`; the webapp can be closed. Each proof is a self-contained script that resets listener `ariel`'s state, calls the API, verifies PostgreSQL via `docker compose exec -T db psql` (no native PostgreSQL driver) and writes its Markdown evidence to `docs/pruebas/` (full spec in [`docs/contratos/webapp-y-pruebas.md`](docs/contratos/webapp-y-pruebas.md#13-escenarios-de-prueba-y-evidencia)):

- `uv run python scripts/proof_1_zero_blind_buttons.py`: no blind buttons, `docker compose stop mcp` and `MCP_ENABLED=false` answer `503 mcp_disabled`.
- `uv run python scripts/proof_2_contextual_skills.py`: contextual selection, all 3 skills on demand, filtered MCP Resources and `no_skill` (`none` / `ambiguous`).
- `uv run python scripts/proof_3_hitl_diff_patch.py`: two-phase HITL (add approved, add cancelled, remove approved) with exact diff, JSON Patch and `403`/`409` guardrails.
- `uv run python scripts/proof_4_traceability_fallback.py`: `mock429` → `groq` failover, `groq` → `openrouter` failover (simulated `429` from Groq, real answer from OpenRouter), `503 llm_unavailable`, `503 time_limit`, end-to-end `audit_trace.jsonl` and anti-leak check.
- `uv run python scripts/export_audit_trace.py`: exports `audit_log` to `docs/pruebas/audit_trace.jsonl`.
- `uv run python scripts/run_all_proofs.py`: deletes the previous evidence, runs all 4 proof scripts in order, stops at the first failure and exits `0` only if all 4 are `APROBADA`. It takes about 10 minutes, because it waits for the free LLM quota before each turn (`PROOF_LLM_PAUSE_SECONDS`).

Never edit the files in `docs/pruebas/` by hand. Only the evidence of a complete run is versioned; `git restore docs/pruebas` discards a local one.

The proof scripts stop the MCP with `docker compose stop mcp` and pass temporary overrides (`MCP_ENABLED=false`, `DEMO_MODE=1`, `FALLBACK_CHAIN`) via subprocess environment on `docker compose up -d --force-recreate --no-deps`, restoring services in `finally` without editing `.env`. Never add a webapp button for that.
