# <img src="docs/assets/logo.png" width="44" height="44" align="absmiddle" alt="AgentOS Studio logo"> AgentOS Studio

[![CI](https://github.com/bunnysayzz/AgentOS/actions/workflows/ci.yml/badge.svg)](https://github.com/bunnysayzz/AgentOS/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Self-hosted agent studio. Your keys. Your data.

AgentOS Studio is a bring-your-own-key control plane for AI agents. Workspaces
with roles, versioned agents and prompts, a ReAct run loop you can call from
outside the UI, tools that resolve fresh on every run, enforcing guardrails,
durable traces with tokens and cost, and memory that chats write and agents
read. You run it on your own infrastructure, connect your own LLM API keys,
and your data stays where you put it.

No per-seat pricing. No inference markup. No data leaving your infrastructure.

<img src="docs/assets/demo.gif" width="960" alt="AgentOS Studio demo: dashboard overview, opening an agent, composing a workflow on the canvas, then running it in the Playground with the live trace, tokens and cost">

## The problem it solves

Running agents in production means keeping track of several things that
usually live in different places:

- LLM keys scattered across developers, environments, and `.env` files
  nobody can audit
- Prompt versions nobody can pin down: which version of a prompt did an
  agent run last week
- No record of what an agent actually did: which tool it called, what it
  cost, why it stopped
- The same chat, agent, and workflow plumbing rebuilt for every project
- No safe way to hand a working agent to someone else

AgentOS Studio puts those pieces in one self-hosted control plane, and
keeps them consistent with each other. A run started in chat shows up on
the dashboard and in telemetry with the same tokens and cost, its trace
shows the tool call, and the memory it wrote is there on the next run.

## Screenshots

Dashboard and agent chat from the guest demo (no sign-in), Teams and
Settings from a local run. Fresh screenshots are in progress; the images
below will be replaced with current ones.

| Dashboard | Agent chat with trace |
|---|---|
| ![Dashboard - workspace overview with agent, workflow, prompt, tool and artifact counts](docs/assets/dashboard.png) | ![Agent chat - a run with its trace, tokens and cost](docs/assets/chat-trace.png) |
| Teams | Settings |
| ![Teams - supervisor team with member agents, runs and schedules](docs/assets/teams.png) | ![Settings - Profile, Security, API Keys and Admin tabs on one page](docs/assets/settings.png) |

## What is inside

| Area | What it does |
|---|---|
| Agents | Configurable models, system prompts, tool bindings, full lifecycle (start, pause, resume, cancel) |
| ReAct runner | A real run loop with tool calling, callable from the UI and from outside: `POST /agents/{id}/runs` (sync, stream, background), trace read-back by run id |
| Playground | Test an agent, orchestrator, or team and see the reply with live tool calls, tokens, cost, and trace |
| Tool sync | One tool registry, resolved fresh at run start. MCP servers refresh on a schedule and on demand, dead servers are isolated and named instead of failing the run, per-tool retry plus circuit breaker, native tool calling on Anthropic and Google |
| Guardrails | Enforcing, not labels: input rail (injection and PII), pre-call budget reservation, approval pause on write tools, SSRF guard, output validation, tool-output rail, full audit trail |
| Super-agent teams | A supervisor agent delegates to member agents with `delegate_to_<member>` tool calls, never prose. Each delegation is a first-class sub-run linked by `parent_run_id`, with its own tokens and cost |
| Orchestrators | Multi-agent orchestration with member agents, runs, and schedules, managed from the Orchestrators page |
| Scheduling | One-time and cron schedules for agents and teams, timezone aware, traced like manual runs with the trigger source shown |
| Workflows | DAG workflows on a visual canvas with manual, webhook, form, and schedule triggers |
| Chat | LLM chat completions through your own providers (OpenAI-compatible) |
| Memory | Session-based persistent memory with search, consolidation, and importance scoring. Chats write it, agents read it |
| Tools | Versioned tool definitions with per-agent binding |
| Prompts | Version-controlled prompt templates with variables and rollback |
| Secrets | Encrypted credential storage, workspace and environment scoped |
| MCP server | A real MCP server at `/mcp` (Streamable HTTP) with 8 tools: list_workspaces, list_agents, run_agent, list_tools, execute_tool, chat, memory_search, memory_store. Connect Claude Desktop, Cursor, Claude Code, or MCP Inspector with an API key from Settings |
| MCP gateway | Custom MCP servers with Verify Connection, curated marketplace, SSRF guardrail |
| GraphQL | The external invocation API at `/graphql`: outside clients and AIs run agents, orchestrators, teams and MCP tools with an API key, same auth and workspace checks as REST. Details: [docs/GRAPHQL.md](docs/GRAPHQL.md) |
| Execution traces | Node-level tracing for agent, team, and workflow runs, with tokens and cost on every run |
| Telemetry | Event logging, audit trails, cost and duration dashboards |
| Evaluations | Test-case suites, LLM-judged runs, pass rates, regression detection |
| A/B testing | Split-test prompt variants, compare scores, latency, and feedback |
| Infrastructure as code | Export and import agents, workflows, prompts, and tools as YAML manifests |
| Community gallery | Publish an agent, or clone one someone else built, with one click |
| Workspaces | Multi-tenant isolation with Owner, Admin, Member, and Viewer roles. Guest mode is a read-only demo; signed-in users get their own Personal workspace |
| Settings | One page, tabs for Profile, Security, API Keys, and Admin. API keys, SSO (generic OIDC), and TOTP 2FA live there |
| Storage | Pluggable databases (Firestore, SQLite, Postgres, MySQL, MongoDB) and any S3-compatible object storage, or local disk |

Full architecture walkthrough (API map, data model, state machines, auth
flow): [ARCHITECTURE.md](ARCHITECTURE.md)

## Quick start

Prereqs: Python 3.12 and Node 22 (the versions CI uses; 3.11+ and 20+
work). No database to install, no migrations to run: tables and
collections are created on first use.

### Fastest path: local mode, no Firebase, no account

Local mode is full use with no account and no Firebase project. Data
lives in a local SQLite file, and signing and encryption keys are
generated automatically.

```bash
# Backend (terminal 1)
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
LOCAL_MODE=1 STORAGE_BACKEND=sqlite uvicorn app.main:app --reload --port 8000

# Frontend (terminal 2)
cd frontend
npm install
VITE_LOCAL_MODE=1 npm run dev   # -> http://localhost:5173
```

Local mode signs you in automatically as the local user
(`local@agentos.local`, superuser) with a default `local` workspace.
Or run both servers at once with `./start.sh` from the repo root.

### Shared mode: multi-user, with Firebase

Shared mode uses Firebase Auth and Cloud Firestore. You need a Firebase
project with Firestore and Auth enabled.

```bash
# Backend (terminal 1)
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # fill in SECRET_KEY, ENCRYPTION_KEY, Firebase keys
uvicorn app.main:app --reload --port 8000

# Frontend (terminal 2)
cd frontend
npm install
cp .env.example .env          # fill in the VITE_FIREBASE_* web config for Google Sign-In
npm run dev                   # -> http://localhost:5173
```

`VITE_API_URL` is optional in dev: the Vite server proxies `/api` and
`/graphql` to the backend on port 8000. Set it only for a split-origin
deploy. The two auth modes are compared in
[docs/README.md](docs/README.md#auth-modes).

Shortcuts: `make dev-backend`, `make dev-frontend`, `make dev` (both),
or `make install` for dependencies.

## Deploy

The repo ships a root [Dockerfile](Dockerfile) and a
[Render Blueprint](render.yaml). Either deploys the whole app as one
service: the backend serves the built frontend, so everything lives on
a single URL.

| Path | What it serves |
|---|---|
| `/` | The app (React frontend) |
| `/gallery` | Public community agent gallery |
| `/admin` | Backend admin console (interactive API docs) |
| `/api/v1/*` | The backend API |
| `/graphql` | The GraphQL API |
| `/health` | Health check (`/ready` is the readiness probe) |
| `/mcp` | The MCP server (Streamable HTTP) |

1. Push this repo to GitHub.
2. In Render: **New + -> Blueprint** (recommended) and select the repo,
   or **New + -> Web Service** and let it pick up the root `Dockerfile`.
3. Set the env vars: `SECRET_KEY`, `ENCRYPTION_KEY`, Firebase
   credentials, and the `VITE_FIREBASE_*` web config if you want Google
   Sign-In.
4. Deploy. No database migrations: shared mode stores everything in
   Cloud Firestore (local mode uses SQLite instead).

Free-tier note: Render spins down free web services after about 15
minutes of inactivity; the first request after idle takes 30-50 seconds
to wake up.

Other hosts, same image:

- **Render**: Blueprint (`render.yaml`) or Web Service from the root `Dockerfile`
- **Railway**: deploy from the repo, see `railway.json`
- **Fly.io**: `flyctl launch` with `fly.toml`
- **Docker / self-host**: `docker build -t agentos . && docker run -p 8000:8000 --env-file backend/.env agentos`, or `docker compose -f docker-compose.prod.yml up --build -d`
- **Vercel / Netlify**: frontend only and browse-only; the API needs a backend host (see the docs)

Every deploy needs the same env vars: `SECRET_KEY`, `ENCRYPTION_KEY`,
Firebase credentials, and any LLM provider keys you want. The default
data store is Cloud Firestore; Postgres, MySQL, MongoDB, and SQLite are
supported instead, see [docs/STORAGE_BACKENDS.md](docs/STORAGE_BACKENDS.md).
Full steps, env vars, and cost notes:
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Architecture

```
                +------------------+
                |  React frontend  |  pages, one store per domain,
                |  Vite + TS       |  TanStack Query, live data only
                +--------+---------+
                         |  REST /api/v1, GraphQL /graphql, Streamable HTTP /mcp
                +--------v---------+
                |  FastAPI backend |  routers (thin) -> services (logic)
                |                  |  -> run store, trace store, tool
                |                  |  registry, guardrails, scheduler
                +--------+---------+
                         |
            +------------+------------+
            |                         |
   +--------v--------+      +---------v--------+
   |  Storage        |      |  LLM providers   |
   |  Firestore /    |      |  BYOK keys,      |
   |  SQLite / SQL / |      |  OpenAI-compat   |
   |  Mongo, S3      |      |  + custom MCP    |
   +-----------------+      +------------------+
```

One chat run, end to end: the frontend posts to the runs API, the runner
resolves the agent's tools fresh from the registry, the model decides
tool calls, guardrails check the input, the budget, and each write tool
before it executes, every step lands in the trace store with tokens and
cost, and the dashboard and telemetry read the same run rows, so the
numbers agree on every page. The same runner backs the UI chat, the
external API, scheduled runs, workflow agent nodes, and team member runs.

## API and MCP

**REST** (base `/api/v1`, interactive docs at `/admin`):

- `POST /agents/{id}/runs`: run an agent. `mode` sync, stream, or
  background (202 plus run id, optional `webhook_url` for the result)
- `GET /agents/{id}/runs/{run_id}`: trace read-back for a run
- `POST /teams/{id}/runs`: same contract for a supervisor team, child
  runs expanded in the trace
- `POST /workspaces/{id}/schedules`: one-time or cron schedules for
  agents and teams
- `GET /workspaces/{id}/memory/sessions`: session list for the Memory page
- `GET /mcp/tools`, `GET /mcp/models`: live tool list and model registry
  for the API key guide

**GraphQL** (`POST /graphql`, same origin): the external invocation
surface. Outside clients and AIs like Claude invoke AgentOS here with
an API key, same auth and workspace checks as REST. Internal
frontend-backend traffic stays on REST.

```bash
curl -s http://localhost:8000/graphql \
  -H "X-API-Key: $AGENTOS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation($ws: ID!, $orch: ID!, $input: String!) { runOrchestrator(workspaceId: $ws, orchestratorId: $orch, input: $input) { runId status output } }",
    "variables": {"ws": "<workspace id>", "orch": "<orchestrator id>", "input": "Draft a launch brief"}
  }'
```

`runAgent`, `runTeam` and `invokeMcpTool` work the same way, sync or
background with polling on the `run` query. Introspection is open to
API-key clients so an AI can discover the schema. Details:
[docs/GRAPHQL.md](docs/GRAPHQL.md).

**MCP server** (`POST /mcp`, Streamable HTTP, auth is a Bearer `agos_`
API key from Settings > API Keys):

```json
{
  "mcpServers": {
    "agentos": {
      "type": "http",
      "url": "http://localhost:8000/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_API_KEY"
      }
    }
  }
}
```

The URL is your own deployment's origin plus `/mcp` (the guide on the
API Keys page fills it in from the app you are looking at). Tools:
`list_workspaces`, `list_agents`, `run_agent`, `list_tools`,
`execute_tool`, `chat`, `memory_search`, `memory_store`. Full details:
[docs/MCP.md](docs/MCP.md).

## Configuration

### Backend (`backend/.env`)

| Variable | Required | Description |
|---|---|---|
| `LOCAL_MODE` | | `1` enables local mode: no Firebase, no account, full use as the local user |
| `AGENTOS_MODE` | | `local` (same as `LOCAL_MODE=1`), `server`, `demo`, or `shared` (default). Pre-selects the first-run wizard mode and the posture defaults; see [docs/GUEST_MODE.md](docs/GUEST_MODE.md) |
| `AGENTOS_AUTH_MODE` | | `local`, `first-admin`, or `shared` (auto from mode). `sso` is not an auth mode and fails startup |
| `AGENTOS_HOST` | | Bind host (default: `127.0.0.1` in local mode, `0.0.0.0` otherwise) |
| `AGENTOS_PUBLIC_URL` | | Canonical public origin, e.g. `https://agentos.example.com` (empty means derive from the request; `sitemap.xml` and `robots.txt` are generated from it) |
| `ROOT_PATH` | | Subpath prefix, e.g. `/agentos` (uvicorn `--root-path`; empty means root hosting) |
| `AGENTOS_PUBLIC_UNAUTHENTICATED_I_UNDERSTAND_THE_RISK` | | `true` allows local mode to bind `0.0.0.0` without auth (explicit opt-in only) |
| `AGENTOS_SETUP_TOKEN` / `AGENTOS_INIT_PASSWORD` | | Gate for first-run `/setup` (else a token is generated and printed in the startup logs) |
| `AGENTOS_ADMIN_EMAIL` / `AGENTOS_ADMIN_NAME` | | Headless setup: nominate the admin on first boot, skip the wizard |
| `AGENTOS_CONFIG_FILE` | | Path to `agentos.yaml` (default: repo-root `agentos.yaml` when present) |
| `AGENTOS_GUEST_ENABLED` / `AGENTOS_DEMO_ENABLED` / `AGENTOS_REGISTRATION_OPEN` / `AGENTOS_GALLERY_PUBLIC` | | Guest, demo, registration, and gallery toggles (also in `agentos.yaml` and Admin Settings) |
| `AGENTOS_DEFAULT_PROVIDER` / `AGENTOS_DEFAULT_MODEL` | | Default provider and model for new agents |
| `AGENTOS_DEMO_BUDGET_MONTHLY_USD` / `AGENTOS_DEMO_BUDGET_DAILY_USD` | | Demo workspace budget caps in USD (default 25 / 5) |
| `AGENTOS_GUEST_CHAT_PER_MINUTE` / `AGENTOS_GUEST_CHAT_PER_HOUR` | | Per-visitor demo-chat caps (default 5 / 20) |
| `AGENTOS_ENABLE_PERSISTENT_CONFIG` | | `false` makes env vars authoritative; Admin UI edits are not saved |
| `AGENTOS_RESET_SETTINGS_ON_START` | | `true` wipes stored deployment settings once at boot (lock-out recovery) |
| `STORAGE_BACKEND` | | `sqlite` (default in local mode), `firestore` (shared mode), `postgres`, `mysql`, `sql`, or `mongo` |
| `SECRET_KEY` | Yes | JWT signing secret (`python -c "import secrets; print(secrets.token_urlsafe(32))"`). Generated automatically in local mode |
| `ENCRYPTION_KEY` | Yes | Secret-encryption key (32+ bytes). Generated automatically in local mode |
| `CORS_ORIGINS` | | JSON list of allowed frontend origins |
| `FIREBASE_PROJECT_ID` | | Firebase project |
| `FIREBASE_CLIENT_EMAIL` / `FIREBASE_PRIVATE_KEY` | | Firebase service account (production Firestore access) |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | | Full service-account JSON; preferred over the individual fields above |
| `FIREBASE_REFRESH_TOKEN` / `FIREBASE_CLIENT_ID` | | Firebase CLI OAuth fallback (local dev) |
| `FIRST_SUPERUSER_EMAIL` | | Email promoted to admin on first sign-in |

### Frontend (`frontend/.env`)

| Variable | Required | Description |
|---|---|---|
| `VITE_API_URL` | | Backend base URL. Optional: the SPA reads it from the backend's `/config.js` at runtime first, then the build-time value, then the same-origin default `/api/v1` (`http://localhost:8000/api/v1` in dev) |
| `VITE_LOCAL_MODE` | | `1` enables local mode in the frontend: no sign-in, local user |
| `VITE_FIREBASE_API_KEY` | | Firebase web API key, only for Google Sign-In |
| `VITE_FIREBASE_AUTH_DOMAIN` | | e.g. `your-project.firebaseapp.com` |
| `VITE_FIREBASE_PROJECT_ID` | | Firebase project ID |
| `VITE_FIREBASE_STORAGE_BUCKET` | | Firebase storage bucket |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | | Firebase sender ID |
| `VITE_FIREBASE_APP_ID` | | Firebase web app ID |

Firebase is optional: email/password auth and the full agent engine work
with zero Firebase config beyond Firestore itself. Google Sign-In
activates only when the `VITE_FIREBASE_*` vars are present. In local
mode Firebase is not needed at all.

## Testing

```bash
make test   # backend + frontend + E2E
```

| Suite | Command |
|---|---|
| Backend (pytest) | `cd backend && pytest -q --cov=app --cov-fail-under=70` |
| Frontend unit (Vitest) | `cd frontend && npm test` |
| Frontend typecheck | `cd frontend && npm run typecheck` |
| Frontend lint | `cd frontend && npm run lint` |
| Frontend build | `cd frontend && npm run build` |
| E2E (Playwright) | `cd frontend && npm run test:e2e` |
| Live smoke (real Firebase) | `cd backend && python ../scripts/smoke_live.py` |

Backend tests run against an in-memory fake Firestore; they never touch
your real data. `scripts/smoke_live.py` boots the app with
`backend/.env` and probes read-only endpoints against real Firebase
(exit 0 means all green). The full pipeline is enforced in CI
(`.github/workflows/ci.yml`).

## Tech stack

- **Backend:** Python 3.12, FastAPI, Firebase Auth (shared mode), pluggable storage: Firestore, SQLite, Postgres, MySQL, MongoDB
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, Zustand, TanStack Query
- **Infra:** Docker, Render Blueprint, GitHub Actions CI
- **Observability:** Sentry (optional, env-gated), privacy-friendly analytics (optional)

## Project structure

```
AgentOS/
├── backend/                 # FastAPI backend (api/, core/, schemas/, services/, tests/)
├── frontend/                # React + Vite frontend (components/, pages/, services/, stores/)
├── docs/                    # Deployment, storage, MCP, GraphQL, guest mode, use cases
├── .github/workflows/ci.yml # CI pipeline
├── Dockerfile               # Single-service image (frontend + backend)
├── render.yaml              # Render Blueprint (one-click deploy)
├── assets/                  # Brand assets
└── Makefile                 # Dev and test shortcuts
```

## Workflows

A workflow is a DAG of nodes, edited on the visual canvas
(`docs/canvas.md`). The engine runs the same DAG the canvas edits.
Nodes run in topological order, and positions never affect execution.

Node types that run: `agent`, `orchestrator`, `team`, `tool`, `prompt`,
`condition`, `switch`, `merge`, `loop`, `sub_workflow`, `transform`,
`deliver`, `approval`, `guardrail`, `wait`. Agent nodes run through the
same ReAct runtime as standalone runs, so an agent keeps its tools
inside a workflow, and its sub-run links to the workflow execution id,
so the workflow trace and the agent trace are one story. Agent and tool
nodes resolve by id first (`config.agent_id`, `config.tool_id`), so
renaming an agent or a tool never breaks a workflow.

- `agent`: runs an agent through the shared runtime. `config.prompt` is
  a template rendered against upstream outputs (`{{node.field}}`) and
  the workflow input (`{{input}}`); without one, the node input decides
  the message.
- `tool`: calls a tool by id, with node inputs resolved from upstream
  outputs the same way.
- `team`: runs a supervisor team as one node.
- `prompt`: renders a stored prompt (`config.prompt_id`, optional
  `config.version` to pin one) or an inline template (`config.prompt`).
  The version used is recorded on the node output, so the run shows
  exactly which prompt version produced its text.
- `condition`: evaluates `config.expression` (`{left, operator, right}`
  with operators equals, not_equals, contains, not_contains, starts_with,
  ends_with, greater_than, less_than, greater_or_equal, less_or_equal,
  is_empty, is_not_empty, or a bare template string). Outgoing edges
  labelled `condition: "true"` / `"false"` follow the matching branch;
  the untaken branch is marked SKIPPED, never run. A node fed by two
  branches runs when any branch reaches it.
- `loop`: runs its body DAG (`config.nodes` / `config.edges`) once per
  item in `config.items` (a `{{node.field}}` ref or a list), with
  `config.item_var` (default `item`) and `config.max_items` (default 10,
  hard cap 100). Body nodes attach to the trace under the loop node.
- `sub_workflow`: runs another workflow as one node
  (`config.workflow_id`). The child is a real execution with its own
  trace and cost, linked by `child_execution_id`. Nesting is capped at
  3 deep and cycles (including a workflow calling itself) fail fast.
- `approval`: parks the run until a human approves or rejects it.

Two limits: approval gates are not supported inside loop or
sub-workflow bodies (the run fails with a clear error instead of
parking somewhere nobody can resume it), and a workflow has one
trigger: manual, webhook, form, or schedule.

Per-node failure handling: a node config can carry `retry`
(`{max_attempts` 1 to 5, `backoff_ms` 0 to 60000, `backoff_factor` 1 to
10) and `on_error` (`stop`, the default, `continue`, or
`continue_with_default` with a `default_output` object). A retried node
records its attempt count on its output and graph node, and each
attempt leaves its own graph node, so the trace shows what was tried.
With `continue`, the run carries on with `{"error": ...}` as the node
output; a failed condition with `continue` counts as false.

Run snapshots: when an execution is created it freezes the DAG, the
workflow version, and every agent node and prompt node it touches
(agent prompt and model, prompt version and content) onto the
execution row. The run executes from that snapshot, so editing the
workflow, renaming or editing an agent, or publishing a new prompt
version mid-run changes the next run, never the one already going.
Resume after approval reads the same snapshot, and if the workflow row
is deleted mid-run the run still finishes from the snapshot. Rows
created before snapshots existed run from the live workflow. The
executions list shows the version each run was frozen at (v1, v2...).
A scheduled workflow run is created by the scheduler, and a scheduled
agent or team run carries `trigger_source: schedule` into its run row
and trace.

## Guardrails

Guardrails are interception points in the run loop
(`backend/app/services/guardrails.py`), not labels. They run on every
agent run, including demo chat and workflow agent nodes, because all of
them go through the same runtime.

- **Input rail.** Before the first model call, the input is scanned for
  prompt-injection phrasing and PII (SSN, card numbers that pass Luhn,
  private keys, API credentials). A hit ends the run with status
  `failed` and zero model spend.
- **Budget reservation.** Before every model call, the estimated max
  cost of the call is reserved against the run budget (`max_cost_usd`)
  and the workspace hard limit. A call that would exceed either is
  blocked before the provider is called.
- **Approval pause.** A tool that writes (POST/PUT/PATCH/DELETE, an
  explicit destructive flag, or an MCP `destructiveHint`) pauses the
  run before executing. State is checkpointed and the run status
  becomes `awaiting_approval`. Resume with
  `POST .../runs/{run_id}/continue` and `{"decision": "approve"}` to
  run it, `{"decision": "edit", "edited_args": {...}}` to run it with
  different args, or `{"decision": "reject"}` to send the rejection
  back to the model as a tool result. A bare continue on an
  approval-parked run is a 400: nothing silently approves a write.
  Calling a destructive tool directly through the MCP server is
  refused with the same message.
- **SSRF guard.** Every outbound tool URL is checked with the same
  guard provider and MCP URLs use. Private, loopback, and link-local
  targets are blocked in hosted mode.
- **Output validation.** An agent can set
  `config.guardrails.output_schema` (JSON Schema). A final answer that
  does not match is sent back to the model with the problems spelled
  out, up to `output_max_retries` (default 2), then the run fails with
  a clear error.
- **Tool-output rail.** A tool result carrying instruction-like text
  has those lines stripped before it re-enters the reasoning loop. The
  full result stays in the trace.
- **Audit trail.** Every tool call is written to the audit log (caller,
  tool, redacted args, status, duration, run id) and every run step
  carries the caller's user id, so the run trace answers who called
  what, when.

Per-agent config lives in `config.guardrails`: `input_rail` (default
true), `output_schema`, `output_max_retries`, `approval_mode`
(`destructive` default, `all`, or `none`),
`approval_required_tools`, `approval_exempt_tools`.

## Teams (supervisor)

A Team is a supervisor agent plus member agents with roles
(`backend/app/services/agent_team_service.py`, API in
`backend/app/api/teams.py`, run loop in
`backend/app/services/supervisor_service.py`). The supervisor does no
real work itself: it delegates with `delegate_to_<member>` tool calls,
exactly the LangGraph `create_supervisor` shape, and finishes with a
synthesis of the member results.

- Supervisor routing only. Sequential and parallel are refused at
  create time (400) instead of stored as if they worked.
- One level deep, no swarm, no hierarchical teams. A member run is a
  plain single-agent run, never another team run.
- Routing is on a tool call, not on prose. A sentence naming a member
  does nothing.
- Handoffs are capped per run (`max_handoffs`, default 10). At the cap
  the supervisor gets one last no-tools call to synthesize from what
  it has.
- A worker gets a short task plus the original request, never the
  supervisor transcript.
- A member that finished its task is never delegated to again in the
  same run, and the same member is never picked twice in a row after a
  success, so two agents cannot ping-pong a task forever.
- A failing sub-agent fails its task, not the whole run: the failure
  comes back as a tool result and the supervisor may retry that member
  once or report the failure.
- Each delegation is a first-class run in the trace store with its own
  run id, tokens and cost, linked by `parent_run_id` on the child and
  `child_run_ids` on the parent. `GET .../teams/{team_id}/runs/{run_id}`
  returns the parent trace with every child run expanded.
- A workflow node of type `team` runs a team as one node (by `team_id`
  or by team name).

## Roadmap

- [x] Agents, workflows, memory, tools, prompts, secrets, artifacts, MCP gateway, tracing, telemetry
- [x] Guest mode (read-only demo) + community agent gallery
- [x] Local mode: full use with no account and no Firebase (SQLite storage)
- [x] GDPR: account data export and deletion
- [x] Agent evals and regression testing (trace-level scoring)
- [x] Budget enforcement: hard limits block chat, threshold webhooks fire
- [x] Shared agent templates (one-click creation) and provider presets
- [x] MCP server marketplace (curated catalog + copy-paste configs)
- [x] Guardrails that enforce: input rail, pre-call budget reservation, approval pause on write tools, SSRF guard on tool calls, output validation with retries, tool-call audit trail
- [x] Supervisor teams: a supervisor agent delegates to member agents with `delegate_to_<member>` tool calls, one level deep, each delegation a first-class sub-run linked by `parent_run_id`
- [x] ReAct runner with external runs API and durable traces
- [x] Tool sync: single registry, fresh resolve at run start, MCP refresh with diffs, dead-server isolation, retry plus circuit breaker
- [x] Scheduling: one-time and cron runs for agents and teams, timezone aware
- [x] One Settings page with tabs, one reusable tab bar, live API key guide
- [x] SSO (generic OIDC) and TOTP 2FA
- [x] Pluggable databases and any S3-compatible storage
- [x] GraphQL external invocation API: run agents, orchestrators, teams and MCP tools with an API key, same auth and workspace checks as REST

## Contributing

AgentOS Studio is open source under the MIT license and welcomes
contributors.

- [Contributing guide](CONTRIBUTING.md): setup, checks, and how to open a PR
- [Code of conduct](CODE_OF_CONDUCT.md): how we treat each other
- [Security policy](SECURITY.md): how to report vulnerabilities privately
- [Governance](GOVERNANCE.md): how decisions and releases work
- [Architecture](ARCHITECTURE.md): how the pieces fit together

Found a bug or have an idea? Open an
[issue](https://github.com/bunnysayzz/AgentOS/issues). Bug reports and
feature requests have templates. PRs should pass the checks listed in
the [Testing](#testing) section and the
[PR template](.github/PULL_REQUEST_TEMPLATE.md).

Thanks to every contributor who has reported a bug or sent a pull
request.

## License

[MIT](LICENSE) - bunnysayzz
