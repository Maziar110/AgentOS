"""Run mutations (PR 8, run start added for external invocation).

Same service functions, same checks, same roles as the REST
twins. GraphQL is the external invocation surface: an outside
client (curl, another service, an AI like Claude) starts agent,
orchestrator and team runs here with an API key, while the
frontend keeps using internal REST. Cancel mirrors
``api/agent_runs.py:cancel_run`` exactly, including the 400 for
a run that already ended. Continue mirrors
``api/agent_runs.py:continue_run`` exactly, including the 400
when a run waits on approval and no decision is given, and the
error field in the envelope when the run is not paused.

Run start mirrors the REST run endpoints: sync blocks and
returns the envelope, background returns a pending run id at
once and the caller polls the ``run`` query. There is no
streaming over GraphQL yet; mode ``stream`` is rejected with a
message that says to poll or use the REST SSE endpoints.
"""

import strawberry
from strawberry.types import Info

from app.graphql.context import GraphQLContext, require_workspace
from app.graphql.mutations.common import (
    _bad_input,
    _not_found,
    build_input,
    map_http_error,
    require_api_key_scope,
    require_signed_in,
    set_fields,
)
from app.graphql.mutations.inputs import ContinueRunInput
from app.graphql.types.run import Run
from app.api.agent_runs import ContinueRun
from app.services import (
    agent_runtime,
    agent_service,
    agent_team_service,
    orchestrator_service,
    run_store,
)


@strawberry.type
class ContinueRunPayload:
    """Continue result: the run envelope REST returns, as fields."""

    run_id: str
    session_id: str | None
    status: str
    output: str | None
    error: str | None
    tool_calls: strawberry.scalars.JSON | None
    usage: strawberry.scalars.JSON | None
    provider: str | None
    model: str | None
    pending_approval: strawberry.scalars.JSON | None


async def _run_in_workspace(
    ctx: GraphQLContext, workspace: dict, run_id: str
) -> dict:
    """Load a run that belongs to this workspace, or 404.

    The run store has no workspace index lookup, so the run is
    fetched by id and its workspace checked, exactly as REST
    does in ``get_workspace_for_run``.
    """
    run = await run_store.get_run(ctx.db, str(run_id))
    if run is None or str(run.get("workspace_id") or "") != str(workspace["id"]):
        raise _not_found("Run not found")
    return run


async def resolve_cancel_run(
    info: Info[GraphQLContext, None], workspace_id: str, id: str
) -> Run:
    """Cancel a run. REST twin: POST .../agent-runs/{id}/cancel."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "write")
    run = await _run_in_workspace(ctx, workspace, id)
    agent = await agent_service.get_agent_by_id(
        ctx.db, str(run.get("agent_id") or "")
    )
    try:
        outcome = await agent_runtime.request_run_cancel(ctx.db, run, agent)
    except ValueError as exc:
        raise _bad_input(str(exc))
    if outcome == "cancelled":
        from app.api.agent_runs import _notify_run_finished

        if agent is not None:
            await _notify_run_finished(ctx.db, agent, run_store.public_run(run))
    return Run.from_public(run_store.public_run(run))


async def resolve_continue_run(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    id: str,
    input: ContinueRunInput,
) -> ContinueRunPayload:
    """Answer an approval prompt, or resume a paused run. REST twin: POST .../agent-runs/{id}/continue."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "write")
    run = await _run_in_workspace(ctx, workspace, id)
    body = build_input(ContinueRun, set_fields(input))
    if str(run.get("status") or "") == "awaiting_approval" and body.decision is None:
        raise _bad_input(
            "Run is waiting for an approval decision: "
            "send {decision: approve|reject|edit}."
        )
    agent = await agent_service.get_agent_by_id(
        ctx.db, str(run.get("agent_id") or "")
    )
    if agent is None:
        raise _not_found("Agent not found")
    decision = None
    if body.decision is not None:
        from app.core.db import now_iso

        decision = {
            "decision": body.decision,
            "edited_args": body.edited_args,
            "note": body.note,
            "decided_by": str(ctx.user.get("id") or ""),
            "decided_at": now_iso(),
        }
    try:
        result = await agent_runtime.continue_run(
            ctx.db, run, agent, str(ctx.user.get("id") or ""), decision
        )
    except Exception as exc:  # noqa: BLE001 - REST maps any error here to 400
        raise _bad_input(str(exc))
    return ContinueRunPayload(
        run_id=str(result.get("run_id") or str(id)),
        session_id=result.get("session_id"),
        status=str(result.get("status") or ""),
        output=result.get("output"),
        error=result.get("error"),
        tool_calls=result.get("tool_calls") or [],
        usage=result.get("usage") or {},
        provider=result.get("provider") or "",
        model=result.get("model") or "",
        pending_approval=result.get("pending_approval"),
    )


@strawberry.type
class RunInvocationPayload:
    """Run start result: the envelope the REST run endpoints return.

    Sync mode fills output, usage and tool calls. Background mode
    returns status ``pending`` with just the run id; poll the
    ``run`` query for status, trace, tokens and cost.
    """

    run_id: str
    session_id: str | None
    status: str
    output: str | None
    error: str | None
    tool_calls: strawberry.scalars.JSON | None
    usage: strawberry.scalars.JSON | None
    total_usage: strawberry.scalars.JSON | None
    provider: str | None
    model: str | None
    pending_approval: strawberry.scalars.JSON | None
    artifact_id: str | None
    child_runs: strawberry.scalars.JSON | None
    handoffs: int | None


def _invocation_payload(result: dict) -> RunInvocationPayload:
    return RunInvocationPayload(
        run_id=str(result.get("run_id") or ""),
        session_id=result.get("session_id"),
        status=str(result.get("status") or ""),
        output=result.get("output"),
        error=result.get("error"),
        tool_calls=result.get("tool_calls") or [],
        usage=result.get("usage") or {},
        total_usage=result.get("total_usage") or {},
        provider=result.get("provider") or "",
        model=result.get("model") or "",
        pending_approval=result.get("pending_approval"),
        artifact_id=result.get("artifact_id"),
        child_runs=result.get("child_runs") or [],
        handoffs=result.get("handoffs"),
    )


def _check_mode(mode: str) -> str:
    mode = (mode or "sync").strip().lower()
    if mode == "stream":
        raise _bad_input(
            "mode stream is not available over GraphQL yet: use "
            "background and poll the run query, or the REST SSE "
            "run endpoints for streaming"
        )
    if mode not in ("sync", "background"):
        raise _bad_input("mode must be sync or background")
    return mode


async def resolve_run_agent(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    agent_id: str,
    input: str,
    mode: str = "sync",
    session_id: str | None = None,
    user_id: str | None = None,
    webhook_url: str | None = None,
    trigger_source: str | None = None,
    max_turns: int | None = None,
    max_tokens_total: int | None = None,
    max_cost_usd: float | None = None,
) -> RunInvocationPayload:
    """Run an agent. REST twin: POST .../agents/{id}/runs.

    Same checks as REST: signed in, workspace member, API key
    needs the write scope. Plain text input, sync or background.
    """
    from app.api.agent_runs import (
        RunCreate,
        _budget_overrides,
        _notify_run_finished,
        _run_background,
    )

    ctx = info.context
    require_signed_in(ctx)
    # REST agent runs use strict membership plus the write scope,
    # no minimum role. Mirror that exactly.
    workspace = await require_workspace(ctx, str(workspace_id), "strict")
    require_api_key_scope("write")
    agent = await agent_service.get_agent_by_id(ctx.db, str(agent_id))
    if agent is None or str(agent.get("workspace_id") or "") != str(workspace["id"]):
        raise _not_found("Agent not found")
    body = build_input(
        RunCreate,
        {
            "input": input,
            "session_id": session_id,
            "user_id": user_id,
            "mode": _check_mode(mode),
            "webhook_url": webhook_url,
            "trigger_source": trigger_source or "api",
            "max_turns": max_turns,
            "max_tokens_total": max_tokens_total,
            "max_cost_usd": max_cost_usd,
        },
    )
    caller_id = body.user_id or str(ctx.user.get("id") or "")
    if body.mode == "background":
        run = await run_store.create_run(
            ctx.db, agent, body.input,
            session_id=body.session_id, user_id=caller_id,
            mode="background", webhook_url=body.webhook_url,
            trigger_source=body.trigger_source,
        )
        from app.services.execution_engine import schedule

        schedule(
            ctx.db, lambda: _run_background(ctx.db, agent, run, body, caller_id)
        )
        return _invocation_payload(
            {
                "run_id": str(run["id"]),
                "session_id": run.get("session_id"),
                "status": "pending",
            }
        )
    result = await agent_runtime.run_agent(
        ctx.db, agent, body.input,
        session_id=body.session_id, user_id=caller_id,
        budget_overrides=_budget_overrides(body),
        trigger_source=body.trigger_source,
    )
    await _notify_run_finished(ctx.db, agent, result)
    return _invocation_payload(result)


async def resolve_run_orchestrator(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    orchestrator_id: str,
    input: str,
    mode: str = "sync",
    session_id: str | None = None,
    user_id: str | None = None,
    webhook_url: str | None = None,
    trigger_source: str | None = None,
    max_handoffs: int | None = None,
    max_turns: int | None = None,
    max_tokens_total: int | None = None,
    max_cost_usd: float | None = None,
) -> RunInvocationPayload:
    """Run an orchestrator. REST twin: POST .../orchestrators/{id}/runs.

    Same checks as REST: signed in, workspace member or above,
    API key needs the write scope. Plain text input, sync or
    background. Child runs come back in ``childRuns``.
    """
    from fastapi import HTTPException

    from app.api.orchestrators import (
        OrchestratorRunCreate,
        _budget_overrides,
        _get_run_agent,
        _notify_orchestrator_run_finished,
        _run_orchestrator_background,
    )
    from app.services import orchestrator_runner

    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "write")
    orchestrator = await orchestrator_service.get_orchestrator_by_id(
        ctx.db, str(orchestrator_id)
    )
    if orchestrator is None or str(orchestrator.get("workspace_id") or "") != str(
        workspace["id"]
    ):
        raise _not_found("Orchestrator not found")
    body = build_input(
        OrchestratorRunCreate,
        {
            "input": input,
            "session_id": session_id,
            "user_id": user_id,
            "mode": _check_mode(mode),
            "webhook_url": webhook_url,
            "trigger_source": trigger_source or "api",
            "max_handoffs": max_handoffs,
            "max_turns": max_turns,
            "max_tokens_total": max_tokens_total,
            "max_cost_usd": max_cost_usd,
        },
    )
    caller_id = body.user_id or str(ctx.user.get("id") or "")
    if body.mode == "background":
        from app.services.execution_engine import schedule

        try:
            run_agent_row = await _get_run_agent(ctx.db, orchestrator)
        except HTTPException as exc:
            raise map_http_error(exc)
        run = await run_store.create_run(
            ctx.db, run_agent_row, body.input,
            session_id=body.session_id, user_id=caller_id,
            orchestrator_id=str(orchestrator["id"]),
            trigger_source=body.trigger_source,
        )
        schedule(
            ctx.db,
            lambda: _run_orchestrator_background(
                ctx.db, orchestrator, run, body, caller_id
            ),
        )
        return _invocation_payload(
            {
                "run_id": str(run["id"]),
                "session_id": run.get("session_id"),
                "status": "pending",
            }
        )
    try:
        result = await orchestrator_runner.run_orchestrator(
            ctx.db, orchestrator, body.input,
            session_id=body.session_id,
            user_id=caller_id,
            budget_overrides=_budget_overrides(body),
            max_handoffs=body.max_handoffs,
            trigger_source=body.trigger_source,
        )
    except orchestrator_runner.OrchestratorRunError as exc:
        raise _bad_input(str(exc))
    await _notify_orchestrator_run_finished(ctx.db, orchestrator, result)
    return _invocation_payload(result)


async def resolve_run_team(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    team_id: str,
    input: str,
    mode: str = "sync",
    session_id: str | None = None,
    user_id: str | None = None,
    webhook_url: str | None = None,
    trigger_source: str | None = None,
    max_handoffs: int | None = None,
    max_turns: int | None = None,
    max_tokens_total: int | None = None,
    max_cost_usd: float | None = None,
) -> RunInvocationPayload:
    """Run a team. REST twin: POST .../teams/{id}/runs.

    Same checks as REST: signed in, workspace member or above,
    API key needs the write scope. Plain text input, sync or
    background. Child runs come back in ``childRuns``.
    """
    from fastapi import HTTPException

    from app.api.teams import (
        TeamRunCreate,
        _budget_overrides,
        _get_supervisor_agent,
        _notify_team_run_finished,
        _run_team_background,
    )
    from app.services import supervisor_service

    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "write")
    team = await agent_team_service.get_team_by_id(ctx.db, str(team_id))
    if team is None or str(team.get("workspace_id") or "") != str(workspace["id"]):
        raise _not_found("Team not found")
    body = build_input(
        TeamRunCreate,
        {
            "input": input,
            "session_id": session_id,
            "user_id": user_id,
            "mode": _check_mode(mode),
            "webhook_url": webhook_url,
            "trigger_source": trigger_source or "api",
            "max_handoffs": max_handoffs,
            "max_turns": max_turns,
            "max_tokens_total": max_tokens_total,
            "max_cost_usd": max_cost_usd,
        },
    )
    caller_id = body.user_id or str(ctx.user.get("id") or "")
    if body.mode == "background":
        from app.services.execution_engine import schedule

        try:
            supervisor = await _get_supervisor_agent(ctx.db, team)
        except HTTPException as exc:
            raise map_http_error(exc)
        run = await run_store.create_run(
            ctx.db, supervisor, body.input,
            session_id=body.session_id, user_id=caller_id,
            team_id=str(team["id"]), trigger_source=body.trigger_source,
        )
        schedule(
            ctx.db,
            lambda: _run_team_background(ctx.db, team, run, body, caller_id),
        )
        return _invocation_payload(
            {
                "run_id": str(run["id"]),
                "session_id": run.get("session_id"),
                "status": "pending",
            }
        )
    try:
        result = await supervisor_service.run_team(
            ctx.db, team, body.input,
            session_id=body.session_id,
            user_id=caller_id,
            budget_overrides=_budget_overrides(body),
            max_handoffs=body.max_handoffs,
            trigger_source=body.trigger_source,
        )
    except supervisor_service.TeamRunError as exc:
        raise _bad_input(str(exc))
    await _notify_team_run_finished(ctx.db, team, result)
    return _invocation_payload(result)
