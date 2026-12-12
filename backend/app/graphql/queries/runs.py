"""Run queries (PR 5).

Each resolver calls the same service function its REST twin calls,
with the same workspace check through ``require_workspace`` from
``context.py``. No business logic lives in resolvers. Runs sort by
``created_at`` descending, which is the order
``run_store.list_runs`` already uses for REST.

Orchestrator and team runs return ``Run`` connections filtered by
orchestrator or team id. There are no Orchestrator or Team types or
single-object queries yet: those land in PR 6. The single-run
resolvers return the run row and let the nested ``steps`` and
``childRuns`` fields load through the loaders, which is the same
shape the REST trace endpoints return (``public_run`` with steps and
expanded children).
"""

from graphql import GraphQLError
from strawberry.types import Info

from app.graphql.context import GraphQLContext, require_workspace
from app.graphql.pagination import build_connection, fetch_all
from app.graphql.types.run import ExecutionTrace, Run, RunConnection
from app.services import (
    agent_service,
    agent_team_service,
    execution_graph_service,
    orchestrator_service,
    run_store,
)


def _not_found(detail: str = "Run not found") -> GraphQLError:
    return GraphQLError(detail, extensions={"code": "NOT_FOUND"})


async def _agent_or_404(ctx: GraphQLContext, workspace: dict, agent_id: str) -> dict:
    agent = await agent_service.get_agent_by_id(ctx.db, str(agent_id))
    if agent is None or str(agent.get("workspace_id") or "") != str(
        workspace["id"]
    ):
        raise _not_found("Agent not found")
    return agent


async def _orchestrator_or_404(
    ctx: GraphQLContext, workspace: dict, orchestrator_id: str
) -> dict:
    orchestrator = await orchestrator_service.get_orchestrator_by_id(
        ctx.db, str(orchestrator_id)
    )
    if orchestrator is None or str(
        orchestrator.get("workspace_id") or ""
    ) != str(workspace["id"]):
        raise _not_found("Orchestrator not found")
    return orchestrator


async def _team_or_404(
    ctx: GraphQLContext, workspace: dict, team_id: str
) -> dict:
    team = await agent_team_service.get_team_by_id(ctx.db, str(team_id))
    if team is None or str(team.get("workspace_id") or "") != str(
        workspace["id"]
    ):
        raise _not_found("Team not found")
    return team


async def resolve_agent_runs(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    agent_id: str,
    first: int | None = None,
    after: str | None = None,
    last: int | None = None,
    before: str | None = None,
) -> RunConnection:
    """Runs for an agent, newest first. REST twin: GET .../agents/{aid}/runs."""
    ctx = info.context
    workspace = await require_workspace(ctx, str(workspace_id), "read")
    agent = await _agent_or_404(ctx, workspace, agent_id)
    rows, total = await fetch_all(
        lambda page, page_size: run_store.list_runs(
            ctx.db, agent_id=str(agent["id"]), page=page, page_size=page_size
        )
    )
    return build_connection(
        RunConnection,
        [Run.from_row(row) for row in rows],
        total,
        info,
        before=before,
        after=after,
        first=first,
        last=last,
    )


async def resolve_agent_run(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    agent_id: str,
    run_id: str,
) -> Run:
    """One agent run, with trace steps via the nested field.

    REST twin: GET .../agents/{aid}/runs/{rid}. A run that belongs to
    another agent 404s here, exactly as REST's ``_get_run_or_404``.
    """
    ctx = info.context
    workspace = await require_workspace(ctx, str(workspace_id), "read")
    agent = await _agent_or_404(ctx, workspace, agent_id)
    run = await run_store.get_run(ctx.db, str(run_id))
    if run is None or str(run.get("agent_id") or "") != str(agent["id"]):
        raise _not_found()
    return Run.from_row(run)


async def resolve_orchestrator_runs(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    orchestrator_id: str,
    first: int | None = None,
    after: str | None = None,
    last: int | None = None,
    before: str | None = None,
) -> RunConnection:
    """Parent runs for an orchestrator, newest first.

    REST twin: GET .../orchestrators/{oid}/runs. Parent runs only,
    exactly as REST passes ``parent_only=True``.
    """
    ctx = info.context
    workspace = await require_workspace(ctx, str(workspace_id), "read")
    orchestrator = await _orchestrator_or_404(ctx, workspace, orchestrator_id)
    rows, total = await fetch_all(
        lambda page, page_size: run_store.list_runs(
            ctx.db,
            workspace_id=str(workspace["id"]),
            orchestrator_id=str(orchestrator["id"]),
            page=page,
            page_size=page_size,
            parent_only=True,
        )
    )
    return build_connection(
        RunConnection,
        [Run.from_row(row) for row in rows],
        total,
        info,
        before=before,
        after=after,
        first=first,
        last=last,
    )


async def resolve_orchestrator_run(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    orchestrator_id: str,
    run_id: str,
) -> Run:
    """One orchestrator parent run. REST twin: GET .../orchestrators/{oid}/runs/{rid}.

    A child run (one with a parent) 404s here, exactly as REST does:
    this endpoint serves parent traces only.
    """
    ctx = info.context
    workspace = await require_workspace(ctx, str(workspace_id), "read")
    orchestrator = await _orchestrator_or_404(ctx, workspace, orchestrator_id)
    run = await run_store.get_run(ctx.db, str(run_id))
    if (
        run is None
        or str(run.get("orchestrator_id") or "") != str(orchestrator["id"])
        or run.get("parent_run_id")
    ):
        raise _not_found("Orchestrator run not found")
    return Run.from_row(run)


async def resolve_team_runs(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    team_id: str,
    first: int | None = None,
    after: str | None = None,
    last: int | None = None,
    before: str | None = None,
) -> RunConnection:
    """Parent runs for a team, newest first.

    REST twin: GET .../teams/{tid}/runs. Parent runs only, exactly
    as REST passes ``parent_only=True``.
    """
    ctx = info.context
    workspace = await require_workspace(ctx, str(workspace_id), "read")
    team = await _team_or_404(ctx, workspace, team_id)
    rows, total = await fetch_all(
        lambda page, page_size: run_store.list_runs(
            ctx.db,
            workspace_id=str(workspace["id"]),
            team_id=str(team["id"]),
            page=page,
            page_size=page_size,
            parent_only=True,
        )
    )
    return build_connection(
        RunConnection,
        [Run.from_row(row) for row in rows],
        total,
        info,
        before=before,
        after=after,
        first=first,
        last=last,
    )


async def resolve_team_run(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    team_id: str,
    run_id: str,
) -> Run:
    """One team parent run. REST twin: GET .../teams/{tid}/runs/{rid}.

    A child run (one with a parent) 404s here, exactly as REST does.
    """
    ctx = info.context
    workspace = await require_workspace(ctx, str(workspace_id), "read")
    team = await _team_or_404(ctx, workspace, team_id)
    run = await run_store.get_run(ctx.db, str(run_id))
    if (
        run is None
        or str(run.get("team_id") or "") != str(team["id"])
        or run.get("parent_run_id")
    ):
        raise _not_found("Team run not found")
    return Run.from_row(run)


async def resolve_execution_trace(
    info: Info[GraphQLContext, None], execution_id: str
) -> ExecutionTrace:
    """One trace for a run or a workflow execution, workspace-checked.

    REST twin: GET .../executions/{eid}/trace. The id may be a
    workflow execution id or an agent/team run id. REST 404s when no
    execution or run with that id exists in the requested workspace,
    and when the trace belongs to another workspace, so a caller who
    cannot read the trace's workspace gets NOT_FOUND here too, not
    FORBIDDEN: the trace must not leak its existence across
    workspaces.
    """
    ctx = info.context
    trace = await execution_graph_service.get_execution_trace(
        ctx.db, str(execution_id)
    )
    if trace is None:
        raise _not_found("Execution not found")
    trace_ws = trace.get("workspace_id")
    if trace_ws:
        try:
            await require_workspace(ctx, str(trace_ws), "read")
        except GraphQLError:
            raise _not_found("Execution not found")
    return ExecutionTrace.from_dict(trace)


async def resolve_runs(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    status: str | None = None,
    parent_only: bool = True,
    first: int | None = None,
    after: str | None = None,
    last: int | None = None,
    before: str | None = None,
) -> RunConnection:
    """Every run in a workspace, newest first.

    Agent, orchestrator and team runs in one list, for external
    clients that poll history without knowing which entity ran.
    Parent runs only by default; pass parentOnly false to include
    child runs.
    """
    ctx = info.context
    workspace = await require_workspace(ctx, str(workspace_id), "read")
    rows, total = await fetch_all(
        lambda page, page_size: run_store.list_runs(
            ctx.db,
            workspace_id=str(workspace["id"]),
            status=status,
            page=page,
            page_size=page_size,
            parent_only=parent_only,
        )
    )
    return build_connection(
        RunConnection,
        [Run.from_row(row) for row in rows],
        total,
        info,
        before=before,
        after=after,
        first=first,
        last=last,
    )


async def resolve_run(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    id: str,
) -> Run:
    """One run by id, for polling a background run to completion.

    Trace steps, tokens and cost ride on the nested fields, the
    same shape the per-entity run queries return.
    """
    ctx = info.context
    workspace = await require_workspace(ctx, str(workspace_id), "read")
    run = await run_store.get_run(ctx.db, str(id))
    if run is None or str(run.get("workspace_id") or "") != str(workspace["id"]):
        raise _not_found()
    return Run.from_row(run)
