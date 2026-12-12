"""Shared helpers for GraphQL mutation resolvers (PR 7).

Mutations mirror the REST writes one for one: same service
function, same workspace check through ``require_workspace``, same
minimum role from ARCHITECTURE.md section 5. No business logic
lives in resolvers.

Errors use GraphQL errors with ``extensions.code`` matching the
REST status codes one for one: 401 UNAUTHENTICATED, 403 FORBIDDEN,
404 NOT_FOUND, 400/422 BAD_USER_INPUT. A service error that
carries a 409 (slug taken) maps to BAD_USER_INPUT: the schema only
defines the four codes above, and a taken slug is a bad input the
caller can fix.
"""

import dataclasses

from graphql import GraphQLError
from pydantic import ValidationError
from strawberry import UNSET

from app.graphql.context import GraphQLContext


def _unauthenticated() -> GraphQLError:
    return GraphQLError(
        "Authentication required", extensions={"code": "UNAUTHENTICATED"}
    )


def _forbidden(detail: str = "Access denied") -> GraphQLError:
    return GraphQLError(detail, extensions={"code": "FORBIDDEN"})


def _not_found(detail: str) -> GraphQLError:
    return GraphQLError(detail, extensions={"code": "NOT_FOUND"})


def _bad_input(detail: str) -> GraphQLError:
    return GraphQLError(detail, extensions={"code": "BAD_USER_INPUT"})


def require_signed_in(ctx: GraphQLContext) -> None:
    """Mutations need a real signed-in user, never the guest.

    REST writes depend on ``get_current_active_user``, which 401s
    a guest before any workspace check runs. The workspace check
    alone would answer FORBIDDEN for a guest with no membership,
    which is the wrong code: a guest is unauthenticated, not
    forbidden.
    """
    if ctx.is_guest:
        raise _unauthenticated()


def map_service_error(exc: Exception) -> GraphQLError:
    """Map a service error to the GraphQL error REST would return.

    Service errors carry ``status_code`` and ``message``, the same
    two fields the REST endpoints turn into HTTPExceptions.
    """
    status = getattr(exc, "status_code", None)
    detail = getattr(exc, "message", None) or str(exc)
    if status == 401:
        return GraphQLError(detail, extensions={"code": "UNAUTHENTICATED"})
    if status == 403:
        return GraphQLError(detail, extensions={"code": "FORBIDDEN"})
    if status == 404:
        return GraphQLError(detail, extensions={"code": "NOT_FOUND"})
    if status in (400, 409, 410, 422):
        # 410 is Gone, e.g. an expired invite: a client error the
        # caller can fix by getting a fresh invite.
        return GraphQLError(detail, extensions={"code": "BAD_USER_INPUT"})
    raise exc


def set_fields(input_obj: object) -> dict:
    """Fields the client actually sent, keyed by Python name.

    Update inputs default every field to ``strawberry.UNSET``, so a
    field the client left out is absent here and the Pydantic
    model's own defaults (or ``exclude_unset`` in the service)
    decide. A field the client set to null on purpose arrives as
    None and stays in the dict, so clearing a value still works.
    """
    out = {}
    for field in dataclasses.fields(input_obj):
        value = getattr(input_obj, field.name)
        if value is not UNSET:
            out[field.name] = value
    return out


def build_input(model_cls, data: dict):
    """Build a Pydantic request body from the set input fields.

    A validation failure is BAD_USER_INPUT, the same answer REST
    gives when FastAPI rejects the body with 422.
    """
    try:
        return model_cls(**data)
    except ValidationError as exc:
        errors = exc.errors()
        first = errors[0] if errors else {}
        loc = ".".join(str(p) for p in first.get("loc", []))
        msg = first.get("msg", "Invalid input")
        detail = f"{loc}: {msg}" if loc else msg
        raise _bad_input(detail)


def map_http_error(exc: Exception) -> GraphQLError:
    """Map an HTTPException from a REST handler to a GraphQL error.

    The auth, setup and demo resolvers call the REST handler
    functions directly (their logic lives in the handler, not a
    service), so their failures arrive as HTTPExceptions. The code
    mapping matches ``map_service_error``, plus 429 RATE_LIMITED
    and 503 UNAVAILABLE for the caps and demo outages those
    handlers answer with.
    """
    status = getattr(exc, "status_code", None)
    detail = getattr(exc, "detail", None)
    message = detail if isinstance(detail, str) else str(detail or exc)
    if status == 401:
        return GraphQLError(message, extensions={"code": "UNAUTHENTICATED"})
    if status == 403:
        return GraphQLError(message, extensions={"code": "FORBIDDEN"})
    if status == 404:
        return GraphQLError(message, extensions={"code": "NOT_FOUND"})
    if status in (400, 409, 410, 422):
        return GraphQLError(message, extensions={"code": "BAD_USER_INPUT"})
    if status == 429:
        return GraphQLError(message, extensions={"code": "RATE_LIMITED"})
    if status == 503:
        return GraphQLError(message, extensions={"code": "UNAVAILABLE"})
    raise exc


def require_api_key_scope(*scopes: str) -> None:
    """Enforce API key scopes, exactly as the REST dependency does.

    No-op for JWT, Firebase, local-mode and guest callers. A key
    that lacks a required scope gets FORBIDDEN. REST applies this
    through ``require_superuser`` and ``require_api_key_scope``;
    GraphQL superuser and API-key-management resolvers call this so
    a read-only key owned by a superuser stays read-only here too.
    """
    from fastapi import HTTPException

    from app.api.deps import check_api_key_scope

    try:
        check_api_key_scope(*scopes)
    except HTTPException as exc:
        raise map_http_error(exc)
