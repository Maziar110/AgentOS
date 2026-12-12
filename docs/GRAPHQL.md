# GraphQL in AgentOS

Short answer: AgentOS is moving to GraphQL only. One API type, one
endpoint, so auth and workspace checks live in exactly one place
instead of drifting between REST and GraphQL. The migration is
phased: this phase adds the backend auth, setup and demo mutations
so the frontend can move next. No REST route is removed yet, and the
list at the bottom says exactly what still runs on REST today. As
each surface moves, its REST routes get deleted, not kept as a
second door.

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

GraphiQL is served only when `DEBUG` is true. In production the IDE
is off and introspection is blocked: an introspection query returns an
error, not the schema. The schema itself is the contract and lives in
`backend/tests/snapshots/schema.graphql`; the frontend generates its
typed client from that file (`graphql-codegen`, `frontend/codegen.ts`),
so a schema change breaks the frontend build instead of failing at
runtime.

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

## What still runs on REST

Nothing here stays on REST on purpose. This is the remaining
migration list, in the order it is being worked through. Until a
surface moves, its REST routes keep the same auth checks; once the
GraphQL replacement works and the frontend uses it, the REST routes
are removed.

- Frontend writes: the backend mutations exist, but most pages still
  call REST for writes until the frontend phase lands. Auth, setup
  and demo pages move first, now that their mutations exist.
- Run start and run streaming (`POST .../runs`, the stream modes,
  MCP gateway chat): needs a start-run mutation plus GraphQL
  subscriptions or SSE transport on the GraphQL endpoint. This is
  also the API-key external trigger surface; it becomes a GraphQL
  mutation with the same key scopes.
- File transfer: artifact upload and download, user data export,
  admin settings export, IaC export and import. Upload moves to
  GraphQL multipart, downloads to signed URLs or a GraphQL field
  that returns one.
- Catalog and misc reads with no field yet: agent templates and
  create-from-template, workspace members list and member removal,
  workflow node-types, execution graph and list, public invite
  preview by token, GitHub-search connection test.
- MCP gateway and marketplace writes that only exist on REST, and
  the MCP protocol server at `/mcp`. The protocol server is not a
  REST API surface; it stays a protocol endpoint.
- Inbound webhooks (`POST /api/v1/webhooks/{token}`) and public
  workflow forms: external systems POST to these, they cannot speak
  GraphQL. They stay as narrow, token-gated ingress endpoints, or
  move to a GraphQL mutation the webhook sender can call, decided
  per surface.
- SSO login and callback: browser redirects to and from the identity
  provider. The session they produce is the same one
  `refreshSession` rotates; the redirect itself cannot be a
  mutation.
- Password change and the Firebase auth-helper proxy (`/__/auth/*`).
- Operational endpoints that are not an API surface: `/health`,
  `/ready`, `/config.js`, sitemap, robots, and serving the frontend
  static files. These stay.
