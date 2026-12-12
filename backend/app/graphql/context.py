"""GraphQL request context and workspace access checks (PR 2).

The context is built by a FastAPI dependency, so it runs the exact
same verifier as REST. It calls ``get_current_user_or_guest``, never
``get_current_user``: that distinction is load-bearing, ``get_current_user``
raises 401 for guests, which would break the public demo over GraphQL.
The guest user is a real context user with ``is_guest=True`` and no
workspace memberships.

Workspace scoping is enforced by one helper, ``require_workspace``,
used by every resolver that takes a workspace id. It calls the one
REST check in ``backend/app/api/workspaces.py`` directly (T3), and
errors surface as GraphQL errors with ``extensions.code`` ``FORBIDDEN``
/ ``NOT_FOUND`` matching REST 403 / 404.
"""

import json
from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from graphql import GraphQLError
from strawberry.fastapi import BaseContext

from app.api.deps import (
    api_key_scheme,
    bearer_scheme,
    get_current_user_or_guest,
    get_guest_user,
    is_guest_user,
)
from app.graphql.operation import PRE_AUTH_FIELDS, operation_fields_allowed
from app.core.database import get_db
from app.core.db import AnyDB
from app.core.enums import MembershipRole
from app.graphql.loaders import Loaders


@dataclass
class GraphQLContext(BaseContext):
    """Per-request GraphQL context.

    ``user`` comes from ``get_current_user_or_guest`` and is never
    None: unauthenticated callers get the synthetic guest user.
    ``loaders`` is built fresh for every request.
    """

    user: dict
    is_guest: bool
    db: AnyDB
    loaders: Loaders = field(default_factory=Loaders)

    def __post_init__(self) -> None:
        super().__init__()


async def _is_pre_auth_operation(request: Request) -> bool:
    """True when the operation only asks for pre-auth root fields.

    Reads the query from the GET params or the JSON body (a batched
    list must be pre-auth in every entry). Anything unparsable is
    not pre-auth: fail closed.
    """
    if request.method == "GET":
        return operation_fields_allowed(
            request.query_params.get("query"),
            request.query_params.get("operationName"),
            PRE_AUTH_FIELDS,
        )
    try:
        payload = json.loads(await request.body() or b"{}")
    except Exception:
        return False
    entries = payload if isinstance(payload, list) else [payload]
    if not entries:
        return False
    return all(
        isinstance(entry, dict)
        and operation_fields_allowed(
            entry.get("query"), entry.get("operationName"), PRE_AUTH_FIELDS
        )
        for entry in entries
    )


async def get_graphql_context(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    api_key: str | None = Depends(api_key_scheme),
    db: AnyDB = Depends(get_db),
) -> GraphQLContext:
    """Build the GraphQL context for one request.

    Passed as ``context_getter`` to the router in ``main.py``. Runs
    the same verifier as REST. When guest mode is off, an
    unauthenticated request raises the same 401 REST raises, before
    any resolver runs, with one exception: an operation made only
    of pre-auth fields (sign-in, sign-up, 2FA challenge, refresh,
    setup, demo chat) resolves as the guest user, because those
    REST entry points are public even with guest mode off and the
    login page must be able to reach them. Each such resolver
    enforces its own rules from there.
    """
    try:
        user = await get_current_user_or_guest(
            credentials=credentials, api_key=api_key, db=db
        )
    except HTTPException:
        if not await _is_pre_auth_operation(request):
            raise
        user = get_guest_user()
    return GraphQLContext(
        user=user,
        is_guest=is_guest_user(user),
        db=db,
        loaders=Loaders(db=db, user=user),
    )


def _forbidden(detail: str = "Access denied") -> GraphQLError:
    return GraphQLError(detail, extensions={"code": "FORBIDDEN"})


def _not_found(detail: str = "Workspace not found") -> GraphQLError:
    return GraphQLError(detail, extensions={"code": "NOT_FOUND"})


# ─── Workspace access: the one REST helper ────────────────
# GraphQL used to mirror the three REST dependencies line by line
# (its own loader, membership fetch, and role hierarchy). That copy
# drifted once already; it now calls ``require_workspace_access``
# from ``app.api.workspaces`` directly, and only translates the
# HTTPException it raises into a GraphQLError with ``extensions.code``
# ``FORBIDDEN`` / ``NOT_FOUND``, matching REST 403 / 404.


async def require_workspace_strict(
    ctx: GraphQLContext, workspace_id: str
) -> dict:
    """Strict membership check: the one helper, no demo carve-out.

    The workspace must exist and the caller must be a member or a
    superuser. Sensitive surfaces (secrets, budgets, evaluations,
    A/B tests) use this, never the guest-readable ``read`` path.
    Guests never pass it: they hold no membership anywhere.
    """
    return await require_workspace(ctx, workspace_id, "strict")


async def _require_workspace_role(
    ctx: GraphQLContext, workspace_id: str, minimum: MembershipRole
) -> dict:
    """Role check through the one helper, for one minimum role.

    Superusers bypass, exactly as REST does. A guest has no role in
    any workspace, so a guest calling a write or admin path gets
    FORBIDDEN, the same answer REST gives a caller with no membership.
    """
    access = "admin" if minimum == MembershipRole.ADMIN else "write"
    return await require_workspace(ctx, workspace_id, access)


async def require_workspace(
    ctx: GraphQLContext, workspace_id: str, access: str = "read"
) -> dict:
    """Check workspace access for a resolver, then return the row.

    ``access`` is ``read``, ``write``, ``admin``, ``owner``, or ``strict``:

    - ``read`` mirrors the guest-readable path: members read their own
      workspaces, guests read the public demo workspace only, and a
      signed-in non-member gets 404 on it, anything else is 403.
      Every read query uses this.
    - ``write`` mirrors a MEMBER role check.
    - ``admin`` mirrors an ADMIN role check.
    - ``owner`` mirrors an OWNER role check.
    - ``strict`` mirrors membership-only access, no demo carve-out,
      for sensitive surfaces.

    The check happens before any data is loaded: a resolver never
    trusts a client-supplied workspace id on its own. API key scopes
    apply here exactly as on REST (``read`` / ``write`` / ``admin``),
    because the context user came through the same verifier.
    """
    from app.api.workspaces import require_workspace_access

    if access == "read":
        kwargs = {"allow_demo_read": True, "required_scope": "read"}
    elif access == "write":
        kwargs = {"minimum_role": MembershipRole.MEMBER, "required_scope": "write"}
    elif access == "admin":
        kwargs = {"minimum_role": MembershipRole.ADMIN, "required_scope": "admin"}
    elif access == "owner":
        kwargs = {"minimum_role": MembershipRole.OWNER, "required_scope": "admin"}
    elif access == "strict":
        kwargs = {"required_scope": "read"}
    else:
        raise ValueError(f"Unknown workspace access level: {access!r}")

    try:
        return await require_workspace_access(ctx.db, ctx.user, workspace_id, **kwargs)
    except HTTPException as e:
        if e.status_code == 404:
            raise _not_found()
        raise _forbidden(str(e.detail) if e.detail else "Access denied")
