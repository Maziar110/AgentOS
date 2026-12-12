"""Demo mutations: guest chat, seed and reset.

GraphQL twins of ``backend/app/api/demo.py``, calling the same
handler functions so the guest caps, provider-key rules and seeding
behaviour cannot drift between transports.

- ``demoChat`` is public, like REST: per-IP caps (5/min, 20/hour by
  default) live in the handler and apply unchanged. The remaining
  counts REST sends as headers come back as payload fields. A
  guest-supplied provider key still rides the ``X-Demo-Api-Key``
  header, never a GraphQL argument, so it stays out of query logs.
- ``seedDemo`` needs a signed-in active user, like REST.
- ``resetDemo`` is superuser only, with the admin API-key scope
  check REST ``require_superuser`` applies.
"""

from datetime import datetime

import strawberry
from fastapi import HTTPException, Response
from strawberry.scalars import JSON
from strawberry.types import Info

from app.api import demo as demo_api
from app.graphql.context import GraphQLContext
from app.graphql.mutations.auth import _request
from app.graphql.mutations.common import (
    _forbidden,
    build_input,
    map_http_error,
    require_api_key_scope,
    require_signed_in,
)
from app.graphql.mutations.inputs import DemoChatMessageInput


@strawberry.type
class DemoChatUsage:
    """Token usage for one demo chat reply."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


@strawberry.type
class DemoChatPayload:
    """One demo chat reply, mirroring the REST completion shape.

    ``choices`` keeps the OpenAI-style choice list REST returns;
    ``remainingMinute`` / ``remainingHour`` are the cap counts REST
    sends as ``X-Demo-Chat-Remaining-*`` headers.
    """

    id: str
    model: str
    provider: str
    choices: JSON
    usage: DemoChatUsage
    cost_usd: float
    created: datetime
    remaining_minute: int | None
    remaining_hour: int | None


@strawberry.type
class DemoSeedPayload:
    """Seed/reset result: the demo workspace plus the REST message."""

    id: strawberry.ID
    name: str | None
    slug: str | None
    message: str


def _seed_payload(result: dict) -> DemoSeedPayload:
    return DemoSeedPayload(
        id=strawberry.ID(str(result.get("id") or "")),
        name=result.get("name"),
        slug=result.get("slug"),
        message=str(result.get("message") or ""),
    )


async def resolve_demo_chat(
    info: Info[GraphQLContext, None],
    agent_id: str,
    messages: list[DemoChatMessageInput],
) -> DemoChatPayload:
    """Chat with a published demo agent. REST twin: POST /demo/chat."""
    ctx = info.context
    body = build_input(
        demo_api.DemoChatRequest,
        {
            "agent_id": agent_id,
            "messages": [
                {"role": m.role, "content": m.content} for m in messages
            ],
        },
    )
    response = Response()
    try:
        result = await demo_api.demo_chat(body, _request(info), response, ctx.db)
    except HTTPException as exc:
        raise map_http_error(exc)
    usage = result.usage or {}
    remaining_minute = response.headers.get("x-demo-chat-remaining-minute")
    remaining_hour = response.headers.get("x-demo-chat-remaining-hour")
    return DemoChatPayload(
        id=result.id,
        model=result.model,
        provider=str(result.provider.value if result.provider else ""),
        choices=result.choices,
        usage=DemoChatUsage(
            prompt_tokens=int(usage.get("prompt_tokens") or 0),
            completion_tokens=int(usage.get("completion_tokens") or 0),
            total_tokens=int(usage.get("total_tokens") or 0),
        ),
        cost_usd=float(result.cost_usd or 0.0),
        created=result.created,
        remaining_minute=int(remaining_minute)
        if remaining_minute is not None
        else None,
        remaining_hour=int(remaining_hour) if remaining_hour is not None else None,
    )


async def resolve_seed_demo(info: Info[GraphQLContext, None]) -> DemoSeedPayload:
    """Seed my demo workspace. REST twin: POST /demo/seed."""
    ctx = info.context
    require_signed_in(ctx)
    if not ctx.user.get("is_active"):
        raise _forbidden("Inactive user account")
    try:
        result = await demo_api.seed_demo(ctx.db, ctx.user)
    except HTTPException as exc:
        raise map_http_error(exc)
    return _seed_payload(result)


async def resolve_reset_demo(info: Info[GraphQLContext, None]) -> DemoSeedPayload:
    """Reset the public demo. REST twin: POST /demo/reset (superuser)."""
    ctx = info.context
    require_signed_in(ctx)
    if not ctx.user.get("is_superuser"):
        raise _forbidden("Superuser required")
    require_api_key_scope("admin")
    try:
        result = await demo_api.reset_demo(ctx.db, ctx.user)
    except HTTPException as exc:
        raise map_http_error(exc)
    return _seed_payload(result)
