"""Setup, admin settings, demo workspace, SSO, 2FA and user queries (PR 6).

Access mirrors REST exactly: ``setupStatus`` and ``ssoConfig`` are
public; ``adminSettings`` / ``storageSettings`` / ``users`` are
superuser only; ``twoFactorStatus`` / ``userLookup`` need a signed-in
user; ``user(id)`` is self or superuser; ``demoWorkspace`` is the
guest-readable demo surface, the only guest query besides public
gallery and public prompts. No business logic lives in resolvers.
"""

from graphql import GraphQLError
from strawberry.types import Info

from app.api.admin import _public_flags
from app.core import deployment
from app.core.collections import ADMIN_AUDIT
from app.core.config import settings
from app.graphql.context import GraphQLContext
from app.graphql.pagination import build_connection, fetch_all
from app.graphql.types.admin import (
    AdminSettings,
    DemoWorkspace,
    SetupStatus,
    SsoConfig,
    StorageSettings,
    TwoFactorStatus,
    User,
    UserConnection,
)
from app.services import auth_service, demo_service, object_storage, two_factor
from app.services import sso as sso_service


def _forbidden(detail: str = "Access denied") -> GraphQLError:
    return GraphQLError(detail, extensions={"code": "FORBIDDEN"})


def _not_found(detail: str = "User not found") -> GraphQLError:
    return GraphQLError(detail, extensions={"code": "NOT_FOUND"})


def _require_superuser(ctx: GraphQLContext) -> None:
    if not ctx.user.get("is_superuser"):
        raise _forbidden("Superuser required")
    # REST require_superuser also caps API keys at the admin scope.
    from app.graphql.mutations.common import require_api_key_scope

    require_api_key_scope("admin")


def _require_signed_in(ctx: GraphQLContext) -> None:
    if ctx.is_guest:
        raise GraphQLError(
            "Authentication required", extensions={"code": "UNAUTHENTICATED"}
        )


async def resolve_setup_status(info: Info[GraphQLContext, None]) -> SetupStatus:
    """First-run setup state. REST twin: GET /admin/setup/status (public)."""
    ctx = info.context
    if settings.is_local_mode:
        row = {
            **_public_flags(ctx.db),
            "setup_required": False,
            "setup_available": False,
            "setup_completed": True,
        }
        return SetupStatus.from_row(row)
    completed = deployment.is_setup_completed(ctx.db)
    required = settings.effective_auth_mode == "first-admin" and not completed
    row = {
        **_public_flags(ctx.db),
        "setup_required": required,
        "setup_available": not completed,
        "setup_completed": completed,
        "setup_token_required": not completed,
    }
    return SetupStatus.from_row(row)


async def resolve_admin_settings(info: Info[GraphQLContext, None]) -> AdminSettings:
    """Every deployment setting. REST twin: GET /admin/settings (superuser)."""
    ctx = info.context
    _require_superuser(ctx)
    resolved = deployment.get_effective_settings(ctx.db)
    file_values = deployment.load_config_file()
    out = {}
    for key, item in resolved.items():
        out[key] = {
            "value": item["value"],
            "source": item["source"],
            "locked": deployment._env_value(key) is not None
            or key in file_values,
            "restart_required": False,
        }
    try:
        audit_rows = ctx.db.query(ADMIN_AUDIT)
        audit_rows.sort(key=lambda r: r.get("created_at") or "", reverse=True)
        audit = [
            {
                "action": r.get("action"),
                "actor": r.get("actor"),
                "at": r.get("created_at"),
                "detail": r.get("detail") or {},
            }
            for r in audit_rows[:20]
        ]
    except Exception:
        audit = []
    stored_mode = deployment.get_stored_mode(ctx.db)
    row = {
        "mode": deployment.effective_mode(ctx.db),
        "mode_source": "env"
        if (settings.AGENTOS_MODE or settings.LOCAL_MODE)
        else ("saved" if stored_mode else "default"),
        "mode_change_note": (
            "Changing mode after setup is a confirmed one-way migration and does not "
            "migrate data: switching storage never moves stored data. Demo mode is "
            "resettable by design."
        ),
        "auth_mode": settings.effective_auth_mode,
        "storage_backend": settings.effective_storage_backend,
        "persistent_config": settings.AGENTOS_ENABLE_PERSISTENT_CONFIG,
        "setup_completed": deployment.is_setup_completed(ctx.db),
        "admin_email": deployment.get_admin_email(ctx.db),
        "settings": out,
        "audit": audit,
    }
    return AdminSettings.from_row(row)


async def resolve_storage_settings(info: Info[GraphQLContext, None]) -> StorageSettings:
    """Object storage config. REST twin: GET /admin/settings/storage (superuser)."""
    ctx = info.context
    _require_superuser(ctx)
    row = object_storage.public_storage_settings(ctx.db)
    return StorageSettings.from_row(row)


async def resolve_demo_workspace(info: Info[GraphQLContext, None]) -> DemoWorkspace:
    """The public demo workspace. REST twin: GET /demo/workspace.

    Guest-readable, the only guest query besides public gallery and
    public prompts. Auto-seeds on first visit, exactly as REST, and
    answers FORBIDDEN when the operator turned demo mode off.
    """
    ctx = info.context
    if not deployment.is_demo_enabled(ctx.db):
        raise _forbidden(
            "Demo mode is disabled on this deployment. Sign in to create your own workspace."
        )
    try:
        summary = await demo_service.demo_workspace_summary(ctx.db)
        if summary is None:
            await demo_service.ensure_demo_workspace(ctx.db)
            summary = await demo_service.demo_workspace_summary(ctx.db)
    except Exception as exc:
        raise GraphQLError(
            f"Demo workspace is not available right now: {exc}",
            extensions={"code": "UNAVAILABLE"},
        )
    if summary is None:
        raise GraphQLError(
            "Demo workspace could not be seeded. Sign in to create your own workspace.",
            extensions={"code": "UNAVAILABLE"},
        )
    return DemoWorkspace.from_row(summary)


async def resolve_sso_config(info: Info[GraphQLContext, None]) -> SsoConfig:
    """SSO posture. REST twin: GET /auth/sso/config (public)."""
    ctx = info.context
    config = sso_service.get_sso_config(ctx.db)
    row = {
        "enabled": config["enabled"],
        "configured": config["configured"],
        "display_name": config["display_name"],
        "issuer_url": config["issuer_url"] if config["configured"] else "",
    }
    return SsoConfig.from_row(row)


async def resolve_two_factor_status(info: Info[GraphQLContext, None]) -> TwoFactorStatus:
    """2FA status for the signed-in user. REST twin: GET /auth/2fa/status."""
    ctx = info.context
    _require_signed_in(ctx)
    row = two_factor.get_status(ctx.db, str(ctx.user.get("id") or ""))
    row["required_by_policy"] = bool(
        deployment.effective_values(ctx.db).get("require_2fa", False)
    )
    return TwoFactorStatus.from_row(row)


async def resolve_users(
    info: Info[GraphQLContext, None],
    first: int | None = None,
    after: str | None = None,
    last: int | None = None,
    before: str | None = None,
) -> UserConnection:
    """All users, newest first. REST twin: GET /users (superuser)."""
    ctx = info.context
    _require_superuser(ctx)

    async def _page(page: int, page_size: int):
        return auth_service.list_users(ctx.db, page=page, page_size=page_size)

    rows, total = await fetch_all(_page)
    return build_connection(
        UserConnection,
        [User.from_dict(row) for row in rows],
        total,
        info,
        before=before,
        after=after,
        first=first,
        last=last,
    )


async def resolve_user(info: Info[GraphQLContext, None], user_id: str) -> User:
    """One user. REST twin: GET /users/{id}: self or superuser."""
    ctx = info.context
    if str(ctx.user.get("id") or "") != str(user_id) and not ctx.user.get(
        "is_superuser"
    ):
        raise _forbidden()
    row = auth_service.get_user_by_id(ctx.db, str(user_id))
    if row is None:
        raise _not_found()
    return User.from_dict(row)


async def resolve_user_lookup(
    info: Info[GraphQLContext, None], email: str
) -> User:
    """Look up a user by email. REST twin: GET /users/lookup.

    Any signed-in user may look a person up, exactly as REST
    allows; the returned shape is the standard User type.
    """
    ctx = info.context
    _require_signed_in(ctx)
    row = auth_service.get_user_by_email(ctx.db, email.strip().lower())
    if row is None:
        raise _not_found("No account found with that email")
    return User.from_dict(row)
