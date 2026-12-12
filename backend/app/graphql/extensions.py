"""Schema extension: Firestore quota exhaustion as a typed GraphQL error.

Strawberry masks an unexpected resolver exception as a generic
"Internal server error" in the ``errors`` array, so a quota hit on any
query (dashboard stats, agents, workflows, ...) used to reach the
frontend as a bare 500 with nothing to act on. This extension wraps
every field resolution and re-raises a quota failure as a ``GraphQLError``
carrying the short reset-time message and ``extensions.code``
``QUOTA_EXHAUSTED``. graphql-core passes a ``GraphQLError`` through
unchanged, so the frontend can tell quota apart from a real 500 and
show the quota card instead of a raw dump. Non-quota errors pass
through untouched and are masked exactly as before.
"""

from __future__ import annotations

from typing import Any

from graphql import GraphQLError
from strawberry.extensions import SchemaExtension
from strawberry.utils.await_maybe import await_maybe

from app.core.quota import (
    QUOTA_EXHAUSTED_CODE,
    QUOTA_EXHAUSTED_MESSAGE,
    is_quota_error,
)


class QuotaErrorExtension(SchemaExtension):
    """Map a Firestore quota failure in any resolver to a typed error."""

    def resolve(self, _next, root: Any, info: Any, *args: Any, **kwargs: Any):  # type: ignore[no-untyped-def]
        async def _resolve():
            try:
                return await await_maybe(_next(root, info, *args, **kwargs))
            except Exception as exc:
                if is_quota_error(exc):
                    raise GraphQLError(
                        QUOTA_EXHAUSTED_MESSAGE,
                        extensions={"code": QUOTA_EXHAUSTED_CODE},
                    ) from exc
                raise

        return _resolve()


class AuthenticatedIntrospectionExtension(SchemaExtension):
    """Introspection for signed-in callers, blocked for guests.

    GraphQL is the external invocation surface, so an outside AI
    or client holding an API key must be able to discover the
    schema at runtime instead of guessing field names from docs.
    The schema is not secret, the project is open source, and
    every field still enforces its own auth and workspace checks.
    Guests and unauthenticated callers keep the old behaviour:
    introspection fields are rejected during validation.
    """

    def on_operation(self):  # type: ignore[no-untyped-def]
        from graphql import NoSchemaIntrospectionCustomRule

        context = getattr(self.execution_context, "context", None)
        is_guest = getattr(context, "is_guest", True)
        if is_guest:
            self.execution_context.validation_rules = (
                self.execution_context.validation_rules
                + (NoSchemaIntrospectionCustomRule,)
            )
        yield
