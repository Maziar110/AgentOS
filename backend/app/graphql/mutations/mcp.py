"""Custom MCP server and marketplace mutations (PR 8).

Same service functions, same workspace checks, same roles as
the REST twins: workspace servers are admin or owner for every
write, verify, test and refresh included, because those three
open network connections to external servers. Marketplace delete
and model seeding are superuser-only on REST for delete; seed
needs only a signed-in user, exactly as REST has it. Auth
material is write-only and never returned.
"""

import strawberry
from strawberry.types import Info

from app.graphql.context import GraphQLContext, require_workspace
from app.graphql.mutations.common import (
    _bad_input,
    _forbidden,
    _not_found,
    build_input,
    map_service_error,
    require_api_key_scope,
    require_signed_in,
    set_fields,
)
from app.graphql.mutations.inputs import (
    McpServerCreateInput,
    McpServerUpdateInput,
)
from app.graphql.types.catalog import (
    McpServer,
    McpServerRefreshResult,
    McpServerTestResult,
)
from app.schemas.mcp import CustomMCPServerCreate, CustomMCPServerUpdate
from app.services import custom_mcp_service, mcp_service


@strawberry.type
class DeleteMcpServerPayload:
    """Delete result: the server as it was, plus a success flag."""

    success: bool
    mcp_server: McpServer


@strawberry.type
class DeleteMcpMarketplaceEntryPayload:
    """Delete result: a success flag (REST answers 204)."""

    success: bool


@strawberry.type
class SeedMcpModelsPayload:
    """Seed result: how many default models were added, plus the message."""

    seeded: int
    message: str


def _require_superuser(ctx: GraphQLContext) -> None:
    if not ctx.user.get("is_superuser"):
        raise _forbidden("Superuser required")
    require_api_key_scope("admin")


async def _server_in_workspace(
    ctx: GraphQLContext, workspace: dict, server_id: str
) -> dict:
    """Load a workspace MCP server that belongs to this workspace, or 404."""
    row = await custom_mcp_service.get_custom_mcp_server(ctx.db, str(server_id))
    if row is None or str(row.get("workspace_id") or "") != str(workspace["id"]):
        raise _not_found("MCP server not found")
    return row


async def resolve_create_mcp_server(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    input: McpServerCreateInput,
) -> McpServer:
    """Add a custom MCP server. REST twin: POST .../mcp-servers (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    data_in = build_input(CustomMCPServerCreate, set_fields(input))
    try:
        row, _result = await custom_mcp_service.create_custom_mcp_server(
            ctx.db, str(workspace["id"]), data_in
        )
    except custom_mcp_service.CustomMCPError as exc:
        raise map_service_error(exc)
    return McpServer.from_row(row)


async def resolve_update_mcp_server(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    id: str,
    input: McpServerUpdateInput,
) -> McpServer:
    """Edit a workspace MCP server. REST twin: PATCH .../mcp-servers/{id} (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    row = await _server_in_workspace(ctx, workspace, id)
    data_in = build_input(CustomMCPServerUpdate, set_fields(input))
    try:
        row, _result = await custom_mcp_service.update_custom_mcp_server(
            ctx.db, row, data_in
        )
    except custom_mcp_service.CustomMCPError as exc:
        raise map_service_error(exc)
    return McpServer.from_row(row)


async def resolve_delete_mcp_server(
    info: Info[GraphQLContext, None], workspace_id: str, id: str
) -> DeleteMcpServerPayload:
    """Delete a workspace MCP server. REST twin: DELETE .../mcp-servers/{id} (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    row = await _server_in_workspace(ctx, workspace, id)
    await custom_mcp_service.delete_custom_mcp_server(ctx.db, row)
    return DeleteMcpServerPayload(success=True, mcp_server=McpServer.from_row(row))


async def resolve_verify_mcp_server(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    input: McpServerCreateInput,
) -> McpServerTestResult:
    """Verify Connection before saving. REST twin: POST .../mcp-servers/verify (Admin+).

    A mutation because it handshakes with the server and lists
    its tools. Nothing is stored.
    """
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    data_in = build_input(CustomMCPServerCreate, set_fields(input))
    try:
        row = await custom_mcp_service.verify_custom_mcp_server(
            ctx.db, str(workspace["id"]), data_in
        )
    except custom_mcp_service.CustomMCPError as exc:
        raise map_service_error(exc)
    return McpServerTestResult.from_row(row)


async def resolve_test_mcp_server(
    info: Info[GraphQLContext, None], workspace_id: str, id: str
) -> McpServerTestResult:
    """Re-run initialize + tools/list on a server. REST twin: POST .../{id}/test (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    row = await _server_in_workspace(ctx, workspace, id)
    result = await custom_mcp_service.test_custom_mcp_server(ctx.db, row)
    return McpServerTestResult.from_row(result)


async def resolve_refresh_mcp_server(
    info: Info[GraphQLContext, None], workspace_id: str, id: str
) -> McpServerRefreshResult:
    """Re-list a server's tools now and store the diff. REST twin: POST .../{id}/refresh (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    row = await _server_in_workspace(ctx, workspace, id)
    result = await custom_mcp_service.refresh_server_tools(ctx.db, row, force=True)
    return McpServerRefreshResult.from_row(result)


async def resolve_enable_mcp_server(
    info: Info[GraphQLContext, None], workspace_id: str, id: str
) -> McpServer:
    """Enable a workspace MCP server. REST twin: POST .../{id}/enable (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    row = await _server_in_workspace(ctx, workspace, id)
    row = await custom_mcp_service.set_custom_mcp_server_enabled(ctx.db, row, True)
    return McpServer.from_row(row)


async def resolve_disable_mcp_server(
    info: Info[GraphQLContext, None], workspace_id: str, id: str
) -> McpServer:
    """Disable a workspace MCP server. REST twin: POST .../{id}/disable (Admin+)."""
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "admin")
    row = await _server_in_workspace(ctx, workspace, id)
    row = await custom_mcp_service.set_custom_mcp_server_enabled(ctx.db, row, False)
    return McpServer.from_row(row)


async def resolve_delete_mcp_marketplace_entry(
    info: Info[GraphQLContext, None], id: str
) -> DeleteMcpMarketplaceEntryPayload:
    """Delete a marketplace entry. REST twin: DELETE /mcp/marketplace/{id} (superuser)."""
    ctx = info.context
    require_signed_in(ctx)
    _require_superuser(ctx)
    if not mcp_service.delete_marketplace_entry(ctx.db, str(id)):
        raise _not_found("Marketplace entry not found")
    return DeleteMcpMarketplaceEntryPayload(success=True)


async def resolve_seed_mcp_models(
    info: Info[GraphQLContext, None],
) -> SeedMcpModelsPayload:
    """Seed default model pricing into the registry. REST twin: POST /mcp/models/seed.

    Idempotent, and any signed-in user may call it, exactly as
    REST allows: the endpoint only depends on
    ``get_current_active_user``.
    """
    ctx = info.context
    require_signed_in(ctx)
    count = await mcp_service.seed_default_models(ctx.db)
    return SeedMcpModelsPayload(
        seeded=int(count),
        message=f"Seeded {count} default models (0 if already seeded)",
    )


@strawberry.type
class InvokeMcpToolPayload:
    """MCP tool call result. ``ok`` false carries the server error."""

    ok: bool
    data: strawberry.scalars.JSON | None
    error: str | None


async def resolve_invoke_mcp_tool(
    info: Info[GraphQLContext, None],
    workspace_id: str,
    server_id: str,
    tool_name: str,
    args: strawberry.scalars.JSON | None = None,
) -> InvokeMcpToolPayload:
    """Call one tool on a workspace or instance MCP server.

    No REST twin: this is the external invocation path, the same
    ``call_custom_mcp_tool`` service agent runs use. Signed in,
    workspace member or above, API key needs the write scope,
    because a tool call can change state on the MCP server. The
    server must belong to this workspace or be instance level.
    """
    ctx = info.context
    require_signed_in(ctx)
    workspace = await require_workspace(ctx, str(workspace_id), "write")
    row = await custom_mcp_service.get_custom_mcp_server(ctx.db, str(server_id))
    if row is None:
        raise _not_found("MCP server not found")
    server_workspace = row.get("workspace_id")
    if server_workspace and str(server_workspace) != str(workspace["id"]):
        raise _not_found("MCP server not found")
    if not (tool_name or "").strip():
        raise _bad_input("toolName is required")
    if args is not None and not isinstance(args, dict):
        raise _bad_input("args must be a JSON object")
    result = await custom_mcp_service.call_custom_mcp_tool(
        ctx.db, str(workspace["id"]), str(server_id), tool_name.strip(), args or {}
    )
    return InvokeMcpToolPayload(
        ok=bool(result.get("ok")),
        data=result.get("data"),
        error=result.get("error"),
    )
