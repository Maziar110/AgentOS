"""Secret and API key mutations (PR 7).

Same service functions, same workspace checks, same roles as the
REST twins: secrets are admin or owner, values are write-only and
never returned. API keys belong to the signed-in user: create
returns the full secret once in the payload and never again, and
delete revokes the caller's own key, exactly as REST does.
"""

import strawberry
from strawberry.types import Info

from app.graphql.context import GraphQLContext, require_workspace
from app.graphql.mutations.common import (
    _not_found,
    build_input,
    map_service_error,
    require_api_key_scope,
    require_signed_in,
    set_fields,
)
from app.graphql.mutations.inputs import (
    ApiKeyCreateInput,
    SecretCreateInput,
    SecretUpdateInput,
)
from app.graphql.types.ops import ApiKey, Secret
from app.schemas.secret import SecretCreate, SecretUpdate
from app.schemas.user import ApiKeyCreate
from app.services import api_key_service, secret_service


@strawberry.type
class DeleteSecretPayload:
    """Delete result: the secret metadata as it was, plus a success flag."""

    success: bool
    secret: Secret


@strawberry.type
class CreateApiKeyPayload:
    """Create result: the key metadata plus the full secret, once.

    The full key is never readable again: the ``apiKeys`` query
    only returns metadata, matching REST.
    """

    success: bool
    api_key: ApiKey
    full_key: str


@strawberry.type
class DeleteApiKeyPayload:
    """Delete result: the revoked key metadata, plus a success flag."""

    success: bool
    api_key: ApiKey


async def _secret_in_workspace(
    ctx: GraphQLContext, workspace: dict, secret_id: str
) -> dict:
    """Load a secret that belongs to this workspace, or 404."""
    row = await secret_service.get_secret_by_id(ctx.db, str(secret_id))
    if row is None or str(row.get("workspace_id") or "") != str(workspace["id"]):
        raise _not_found("Secret not found")
    return row


async def resolve_create_secret(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    input: SecretCreateInput,
) -> Secret:
    """Create a secret. REST twin: POST /workspaces/{id}/secrets (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    secret_in = build_input(SecretCreate, set_fields(input))
    try:
        row = await secret_service.create_secret(
            ctx.db, str(workspace["id"]), secret_in
        )
    except secret_service.SecretError as exc:
        raise map_service_error(exc)
    return Secret.from_row(row)


async def resolve_update_secret(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    secret_id: str,
    input: SecretUpdateInput,
) -> Secret:
    """Update a secret. REST twin: PATCH .../secrets/{id} (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    row = await _secret_in_workspace(ctx, workspace, secret_id)
    secret_in = build_input(SecretUpdate, set_fields(input))
    row = await secret_service.update_secret(ctx.db, row, secret_in)
    return Secret.from_row(row)


async def resolve_delete_secret(
    info: Info[GraphQLContext, None], workspace_id: str, secret_id: str
) -> DeleteSecretPayload:
    """Delete a secret. REST twin: DELETE .../secrets/{id} (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    row = await _secret_in_workspace(ctx, workspace, secret_id)
    await secret_service.delete_secret(ctx.db, row)
    return DeleteSecretPayload(success=True, secret=Secret.from_row(row))


async def resolve_create_api_key(
    info: Info[GraphQLContext, None], input: ApiKeyCreateInput
) -> CreateApiKeyPayload:
    """Create an API key. REST twin: POST /api-keys."""
    ctx = info.context
    require_signed_in(ctx)
    require_api_key_scope("admin")
    key_in = build_input(ApiKeyCreate, set_fields(input))
    row, full_key = await api_key_service.create_api_key(
        ctx.db, str(ctx.user.get("id") or ""), key_in
    )
    return CreateApiKeyPayload(
        success=True, api_key=ApiKey.from_row(row), full_key=full_key
    )


async def resolve_delete_api_key(
    info: Info[GraphQLContext, None], key_id: str
) -> DeleteApiKeyPayload:
    """Revoke an API key. REST twin: DELETE /api-keys/{id}.

    A key that does not exist, or belongs to another user, 404s:
    ``revoke_api_key`` is scoped to the caller, same as REST.
    """
    ctx = info.context
    require_signed_in(ctx)
    require_api_key_scope("admin")
    user_id = str(ctx.user.get("id") or "")
    row = await api_key_service.get_api_key_by_id(ctx.db, str(key_id), user_id)
    if row is None:
        raise _not_found("API key not found")
    try:
        await api_key_service.revoke_api_key(ctx.db, str(key_id), user_id)
    except api_key_service.ApiKeyNotFoundError as exc:
        raise map_service_error(exc)
    row = dict(row)
    row["is_active"] = False
    return DeleteApiKeyPayload(success=True, api_key=ApiKey.from_row(row))
