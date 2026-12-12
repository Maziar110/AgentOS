# GraphQL in AgentOS

Short answer: GraphQL is the external invocation surface. Outside
clients, curl, another service, an AI like Claude, invoke AgentOS
over GraphQL with an API key: run agents, orchestrators and teams,
call MCP tools, read runs, traces, tokens and cost. The internal
frontend-backend REST API stays as it is; the app itself keeps
using it. Both surfaces run the same auth verifier and the same
workspace checks, so a key that cannot do something over REST
cannot do it over GraphQL either.

## Endpoint

One endpoint, `POST /graphql`, on the same origin as the app. Queries
may also travel over `GET` (`?query=...`), so cacheable reads work
like any GET. There is no subscription transport in v1: run streaming
stays on REST SSE.

Queries and mutations both run over `POST /graphql`. Auth is part of
the schema now: `localSignin`, `localSignup`, `firebaseSignin`,
`refreshSession`, `logout`, `logoutAll`, the `twoFactor*` mutations,
`completeSetup`, and the demo mutations `demoChat`, `seedDemo` and
`resetDemo`. A login that needs a second factor returns
`twoFactorRequired: true` with a `challengeToken` in the payload
instead of tokens; trade it plus the code through
`twoFactorChallenge`. Pre-setup, the endpoint only answers
`setupStatus` and `completeSetup`, everything else gets the same 409
`SETUP_REQUIRED` REST gives.

GraphiQL is served only when `DEBUG` is true. Introspection is open
to signed-in users and API-key clients, so an external AI can
discover the schema at runtime instead of guessing field names from
docs. Guests and unauthenticated callers are blocked. The schema is
not secret, this project is open source, and every field still
enforces its own auth and workspace checks. The committed contract
lives in `backend/tests/snapshots/schema.graphql`; the frontend
generates its typed client from that file (`graphql-codegen`,
`frontend/codegen.ts`), so a schema change breaks the frontend
build instead of failing at runtime.

## Auth

The same verifier and the same workspace checks as REST. Send one of:

- `Authorization: Bearer <jwt>` (a signed-in user session), or
- `X-API-Key: <key>` (an API key from Settings > API Keys), or
- `Authorization: Bearer <key>` (an API key also works as a Bearer token).

No token means the guest user: guests can resolve the public roots
(`demoWorkspace`, `galleryAgents`, `publicPrompts`, `setupStatus`,
`ssoConfig`) and the pre-auth mutations (sign-in, sign-up, Firebase
exchange, refresh, the 2FA challenge and challenge-token setup,
`completeSetup` while setup is incomplete, and capped `demoChat`).
Those entry points work even when guest mode is off, same as the
public REST routes did. Any other root field errors `FORBIDDEN` or
`UNAUTHENTICATED` for a guest. Auth mutations also charge the old
REST auth rate-limit bucket (20/min/IP by default) on top of the
GraphQL bucket, so moving sign-in here does not raise the
brute-force ceiling. Every other query and mutation
takes a `workspaceId` and checks membership first, with the same role
rules as its REST twin (viewer 0, member 1, admin 2, owner 3;
superusers bypass). Secret values and API key secrets never appear in
the schema: `createApiKey` returns the secret once, in the mutation
payload, and never again.

## Errors

GraphQL returns HTTP 200 with an `errors` array. Each error carries
`extensions.code`, matching the REST status code one for one:

| code | REST equivalent |
| --- | --- |
| `UNAUTHENTICATED` | 401 |
| `FORBIDDEN` | 403 |
| `NOT_FOUND` | 404 |
| `BAD_USER_INPUT` | 400 / 422 |
| `RATE_LIMITED` | 429 |
| `UNAVAILABLE` | 503 |

## Example queries

Dashboard numbers in one query (this is what the Dashboard page
fetches; before GraphQL it took six REST calls):

```graphql
query DashboardStats($workspaceId: ID, $days: Int) {
  dashboardStats(workspaceId: $workspaceId, days: $days) {
    workspaceCount
    callCount
    totalTokens
    totalCostUsd
    modelCount
    keyCount
    isGuest
    isDemo
  }
}
```

A list page, Relay style. Every list field returns a connection:
`edges { cursor node }`, `pageInfo { hasNextPage ... }`, and
`totalCount`. Arguments are `first` / `after` / `last` / `before`;
`first` is capped at 100. Cursors are opaque base64 page offsets in
v1, matching the REST lists, so inserting rows while walking a list
can shift pages.

```graphql
query Agents($workspaceId: ID!) {
  agents(workspaceId: $workspaceId, first: 100) {
    edges {
      node {
        id
        name
        description
        modelProvider
        modelName
        status
        published
      }
    }
    totalCount
  }
}
```

A run with its trace steps, one query instead of a run fetch plus a
trace fetch:

```graphql
query RunTrace($workspaceId: ID!, $agentId: ID!, $runId: ID!) {
  agentRun(workspaceId: $workspaceId, agentId: $agentId, runId: $runId) {
    id
    status
    totalTokens
    costUsd
    steps(first: 10) {
      edges {
        node {
          seq
          kind
          name
          status
          durationMs
          costUsd
        }
      }
    }
  }
}
```

Nested fields carry the relationships, so one query replaces several
REST calls: `Workspace.agents`, `Agent.runs`, `Run.steps`,
`Run.childRuns`, `Orchestrator.members` (resolved to `Agent` objects),
`Prompt.versions`, `Workflow.executions`, `TelemetryEvent.run`. Every
nested list is a connection with the same pagination rules.

## Example mutation

Mutations run serially in document order. Every mutation returns the
changed object, so the client can confirm the write without a refetch.

```graphql
mutation CreateAgent($workspaceId: ID!, $input: AgentCreateInput!) {
  createAgent(workspaceId: $workspaceId, input: $input) {
    id
    name
    status
  }
}
```

```json
{
  "workspaceId": "<workspace id>",
  "input": {
    "name": "Research Analyst",
    "modelProvider": "openai",
    "modelName": "gpt-4o-mini"
  }
}
```

## Limits

One endpoint, one rate-limit bucket, arbitrary nesting: the endpoint
is guarded three ways, all enforced before any resolver runs.

| Limit | Value | What happens past it |
| --- | --- | --- |
| Query depth | 10 | `'<op>' exceeds maximum operation depth of 10` |
| Query complexity | 5000 | `'<op>' exceeds maximum query complexity of 5000 (estimated N)` |
| Rate limit | 300 requests/min/IP (`RATE_LIMIT_GRAPHQL_PER_MIN`) | HTTP 429 with `Retry-After: 60` |

Complexity is an upper-bound estimate, not a prediction: every field
costs 1, and a connection field multiplies its subtree by the page
size it asks for (`first` / `last`, capped at 100; a variable or
absent page size is estimated at the max, 100). The heaviest page the
app ships today measures 1801, so the budget leaves room while still
rejecting a nested-connection fan-out. Each request logs its estimate
(`graphql query cost operation=... complexity=...` and `graphql query
depth operation=... depth=...`), so a spike is visible before it is a
problem.

## Invoke AgentOS from outside

This is the part external clients use. Create an API key in
Settings > API Keys with the `read` and `write` scopes, then send
it as `X-API-Key`. Run start needs the `write` scope, reads need
`read`, same as REST.

Run an orchestrator and get the result in one call:

```bash
curl -s https://your-agentos.example.com/graphql \
  -H "X-API-Key: $AGENTOS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation($ws: ID!, $orch: ID!, $input: String!) { runOrchestrator(workspaceId: $ws, orchestratorId: $orch, input: $input) { runId status output childRuns usage totalUsage } }",
    "variables": {
      "ws": "<workspace id>",
      "orch": "<orchestrator id>",
      "input": "Research the competitive landscape and draft a launch brief"
    }
  }'
```

`runAgent(workspaceId, agentId, input)` and
`runTeam(workspaceId, teamId, input)` work the same way. Input is
plain text. Optional arguments on all three: `mode` (`sync` by
default, or `background`), `sessionId`, `userId`, `webhookUrl`,
`triggerSource`, `maxTurns`, `maxTokensTotal`, `maxCostUsd`, and
`maxHandoffs` on orchestrator and team runs.

Background mode returns at once with `status: "pending"` and a
`runId`. There is no streaming over GraphQL yet, so poll the `run`
query until the status settles:

```graphql
query PollRun($workspaceId: ID!, $runId: ID!) {
  run(workspaceId: $workspaceId, id: $runId) {
    id
    status
    output
    errorMessage
    totalTokens
    costUsd
    steps(first: 50) {
      edges { node { seq kind name status durationMs costUsd } }
    }
    childRuns(first: 20) {
      edges { node { id agentName status totalTokens costUsd } }
    }
  }
}
```

If a run parks on an approval gate, answer it with
`continueRun(workspaceId, id, input: {decision: "approve"})` and
stop it with `cancelRun(workspaceId, id)`. The `runs` query lists
every run in a workspace, newest first, agent, orchestrator and
team together.

Call a tool on an MCP server connected to the workspace:

```bash
curl -s https://your-agentos.example.com/graphql \
  -H "X-API-Key: $AGENTOS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "mutation($ws: ID!, $server: ID!) { invokeMcpTool(workspaceId: $ws, serverId: $server, toolName: \"echo\", args: {text: \"hi\"}) { ok data error } }",
    "variables": { "ws": "<workspace id>", "server": "<mcp server id>" }
  }'
```

List servers and their tools first with the `mcpServers` and
`mcpTools` queries. A tool call needs the `write` scope, because
it can change state on the MCP server. The server must belong to
the workspace or be an instance-level server.

### Letting an AI drive AgentOS

An AI client like Claude needs three things: the endpoint, an API
key, and the ids. It can discover everything else by
introspection, which is open to API-key clients:

```bash
curl -s https://your-agentos.example.com/graphql \
  -H "X-API-Key: $AGENTOS_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"query": "{ __type(name: \"Mutation\") { fields { name description } } }"}'
```

Then find the workspace and what can run in it:

```graphql
query Discover {
  workspaces(first: 10) {
    edges { node { id name } }
  }
}

query Runnable($workspaceId: ID!) {
  agents(workspaceId: $workspaceId, first: 50) {
    edges { node { id name status } }
  }
  orchestrators(workspaceId: $workspaceId, first: 50) {
    edges { node { id name strategy } }
  }
  teams(workspaceId: $workspaceId, first: 50) {
    edges { node { id name } }
  }
  mcpServers(workspaceId: $workspaceId, first: 50) {
    edges { node { id name enabled } }
  }
}
```

With those ids the AI calls `runAgent`, `runOrchestrator`,
`runTeam` or `invokeMcpTool` as above, polls `run` for background
runs, and reads `totalTokens` and `costUsd` off the result. Give
the key only the scopes it needs: `read` plus `write` to invoke,
never `admin` unless it manages the workspace.

## What stays on REST

The internal frontend-backend API. The app itself talks REST to
its own backend; that link is not an external surface and is not
being migrated. A few protocol and ingress endpoints also stay
where they are, because the other side cannot speak GraphQL:

- The MCP protocol server at `/mcp`, for MCP clients.
- Inbound webhooks and public workflow forms, external systems
  POST to these.
- SSO login and callback, browser redirects to and from the
  identity provider.
- Run streaming over SSE (`.../runs/{id}/stream`). GraphQL
  clients poll the `run` query instead.
- Operational endpoints: `/health`, `/ready`, `/config.js`,
  sitemap, robots, and serving the frontend static files.

Everything an outside client invokes, agents, orchestrators,
teams, workflows, tools, MCP tools, runs and traces, is on
GraphQL with the same auth and scopes as REST.
