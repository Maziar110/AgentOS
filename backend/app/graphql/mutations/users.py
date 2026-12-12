"""User mutations (PR 8).

Same service functions, same checks, same roles as the REST
twins. Delete-me permanently wipes the caller's own data
(superuser or not, it is their own account). Updating a
profile is the user themself or a superuser, and an email
already taken by someone else is a 409, exactly as REST.
Deleting another user is superuser only, and a superuser
cannot delete themself this way: REST says to use delete-me
for that.
"""

import strawberry
from strawberry.types import Info

from app.graphql.context import GraphQLContext
from app.graphql.mutations.common import (
    _bad_input,
    _forbidden,
    _not_found,
    build_input,
    require_api_key_scope,
    require_signed_in,
    set_fields,
)
from app.graphql.mutations.inputs import UserUpdateInput
from app.graphql.types.admin import User
from app.schemas.user import UserUpdate
from app.services import account_service, auth_service


@strawberry.type
class DeleteUserPayload:
    """Delete result: the user id, plus a success flag."""

    success: bool
    user_id: str


async def resolve_delete_current_user(
    info: Info[GraphQLContext, None],
) -> DeleteUserPayload:
    """Permanently delete my own account and all my data. REST twin: DELETE /users/me."""
    ctx = info.context
    require_signed_in(ctx)
    user_id = str(ctx.user.get("id") or "")
    await account_service.delete_user_data(ctx.db, ctx.user)
    return DeleteUserPayload(success=True, user_id=user_id)


async def resolve_update_user(
    info: Info[GraphQLContext, None], id: str, input: UserUpdateInput
) -> User:
    """Update a user profile. REST twin: PATCH /users/{id} (self or superuser)."""
    ctx = info.context
    require_signed_in(ctx)
    is_self = str(ctx.user.get("id") or "") == str(id)
    if not is_self and not ctx.user.get("is_superuser"):
        raise _forbidden("Access denied")
    user = auth_service.get_user_by_id(ctx.db, str(id))
    if user is None:
        raise _not_found("User not found")
    body = build_input(UserUpdate, set_fields(input))
    updates = body.model_dump(exclude_unset=True)
    if updates.get("email"):
        existing = auth_service.get_user_by_email(ctx.db, updates["email"])
        if existing and str(existing.get("id") or "") != str(id):
            raise _bad_input("A user with this email already exists")
    updated = auth_service.update_user(ctx.db, str(id), updates)
    if updated is None:
        raise _not_found("User not found")
    return User.from_dict(updated)


async def resolve_delete_user(
    info: Info[GraphQLContext, None], id: str
) -> DeleteUserPayload:
    """Soft-delete a user. REST twin: DELETE /users/{id} (superuser)."""
    ctx = info.context
    require_signed_in(ctx)
    if not ctx.user.get("is_superuser"):
        raise _forbidden("Superuser required")
    require_api_key_scope("admin")
    user = auth_service.get_user_by_id(ctx.db, str(id))
    if user is None:
        raise _not_found("User not found")
    if str(user.get("id") or "") == str(ctx.user.get("id") or ""):
        raise _bad_input("Cannot delete yourself")
    auth_service.soft_delete_user(ctx.db, str(id))
    return DeleteUserPayload(success=True, user_id=str(id))
