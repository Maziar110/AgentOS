"""Auth mutations: sign-in, sign-up, session and 2FA.

These are the GraphQL twins of ``backend/app/api/auth.py``. The
logic for these flows lives in the REST handlers themselves (the
2FA challenge decision, session issuing, challenge-token checks),
not in a service underneath, so the resolvers call the same handler
functions with the same Pydantic bodies. One implementation, two
transports, no drift: when REST auth goes away, the handlers move
and these resolvers keep calling them.

Access mirrors REST exactly:

- ``localSignin`` / ``localSignup`` / ``firebaseSignin`` /
  ``twoFactorChallenge`` / ``refreshSession`` are pre-auth entry
  points, callable as guest, same as the public REST routes.
- ``twoFactorSetup`` / ``twoFactorVerifySetup`` take a signed-in
  user or a login challenge token, same as REST ``get_optional_user``.
- ``twoFactorDisable`` / ``twoFactorRegenerateBackupCodes`` /
  ``logout`` / ``logoutAll`` need a signed-in user. Account-security
  writes additionally need an admin-scoped key when the caller
  authed with an API key, so a read-only key cannot turn 2FA off.

A login that needs a second factor is not an error here: REST
answers 401 with a structured challenge detail, GraphQL returns it
in the payload (``twoFactorRequired``, ``challengeToken``,
``setupRequired``) so the login page branches on data, not on
parsing an error. Every other failure keeps the REST status as the
GraphQL error code.

Rate limiting: REST auth routes sit in the 20/min/IP auth bucket.
GraphQL sits in its own 300/min bucket, so these resolvers also
charge the auth bucket, shared with REST, at the same limit.
"""

import strawberry
from fastapi import HTTPException
from strawberry.types import Info

from app.api import auth as auth_api
from app.core.config import settings
from app.core.rate_limit import check_scoped_limit
from app.graphql.context import GraphQLContext
from graphql import GraphQLError

from app.graphql.mutations.common import (
    build_input,
    map_http_error,
    require_api_key_scope,
    require_signed_in,
)
from app.graphql.types.admin import User


@strawberry.type
class AuthPayload:
    """A login or session result.

    On success: tokens (local and challenge logins) and the user.
    Firebase sign-in returns the user only, the session token stays
    the Firebase ID token, exactly as REST. When the account needs
    a second factor, ``twoFactorRequired`` is true and
    ``challengeToken`` carries the challenge instead of tokens.
    """

    access_token: str | None
    refresh_token: str | None
    token_type: str
    user: User | None
    two_factor_required: bool
    challenge_token: str | None
    setup_required: bool


@strawberry.type
class TwoFactorSetupPayload:
    """TOTP enrolment material, shown once, same as REST."""

    secret: str
    otpauth_url: str
    qr_svg_data_uri: str


@strawberry.type
class TwoFactorVerifySetupPayload:
    """Backup codes after enrolment, plus a session when the setup
    finished a login challenge."""

    backup_codes: list[str]
    access_token: str | None
    refresh_token: str | None
    user: User | None


@strawberry.type
class BackupCodesPayload:
    """Fresh backup codes, shown once, same as REST."""

    backup_codes: list[str]


@strawberry.type
class TwoFactorDisablePayload:
    """2FA-off confirmation message, same as REST."""

    message: str


@strawberry.type
class LogoutPayload:
    """Logout result. ``revoked`` counts sessions for logoutAll."""

    success: bool
    revoked: int | None


def _request(info: Info[GraphQLContext, None]):
    """The HTTP request behind this operation, for headers and IP.

    The REST handlers read user-agent, client IP and the
    Authorization header from it. Contexts built without a request
    (unit tests) get an empty one.
    """
    request = getattr(info.context, "request", None)
    if request is not None:
        return request
    from starlette.requests import Request

    return Request(
        {"type": "http", "method": "POST", "headers": [], "client": ("unknown", 0)}
    )


def _client_ip(request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip() or "unknown"
    return (request.client.host if request.client else None) or "unknown"


def _charge_auth_rate_limit(info: Info[GraphQLContext, None]) -> None:
    """Charge the REST auth bucket (20/min/IP by default).

    Without this, moving sign-in to GraphQL would quietly raise the
    brute-force ceiling from the auth limit to the GraphQL limit.
    """
    if not settings.RATE_LIMIT_ENABLED:
        return
    limit = max(settings.RATE_LIMIT_AUTH_PER_MIN, 1)
    if not check_scoped_limit(f"auth:{_client_ip(_request(info))}", limit):
        raise GraphQLError(
            f"Too many requests. Limit is {limit} requests per minute. "
            "Please slow down.",
            extensions={"code": "RATE_LIMITED"},
        )


def _payload_from_tokens(result) -> AuthPayload:
    """LocalAuthResponse (or its dict shape) to AuthPayload."""
    user = result.user if hasattr(result, "user") else result.get("user")
    if user is not None and not isinstance(user, dict):
        user = user.model_dump()
    return AuthPayload(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        token_type=result.token_type or "bearer",
        user=User.from_dict(user) if user else None,
        two_factor_required=False,
        challenge_token=None,
        setup_required=False,
    )


def _challenge_payload(exc: HTTPException) -> AuthPayload | None:
    """The 2FA challenge detail as a payload, or None if not one."""
    detail = exc.detail
    if (
        exc.status_code == 401
        and isinstance(detail, dict)
        and detail.get("code") == "two_factor_required"
    ):
        return AuthPayload(
            access_token=None,
            refresh_token=None,
            token_type="bearer",
            user=None,
            two_factor_required=True,
            challenge_token=detail.get("challenge_token"),
            setup_required=bool(detail.get("setup_required")),
        )
    return None


def _optional_user(ctx: GraphQLContext) -> dict | None:
    """Signed-in user or None, mirroring REST ``get_optional_user``.

    The GraphQL context user is the synthetic guest when nobody is
    signed in; REST would hand the handler None there, and the
    handler then demands a challenge token.
    """
    if ctx.is_guest:
        return None
    require_api_key_scope("admin")
    return ctx.user


async def resolve_local_signup(
    info: Info[GraphQLContext, None],
    email: str,
    password: str,
    full_name: str | None = None,
) -> AuthPayload:
    """Create a local account. REST twin: POST /auth/local/signup."""
    _charge_auth_rate_limit(info)
    body = build_input(
        auth_api.LocalAuthRequest,
        {"email": email, "password": password, "full_name": full_name},
    )
    try:
        result = await auth_api.local_signup(body, _request(info), info.context.db)
    except HTTPException as exc:
        raise map_http_error(exc)
    return _payload_from_tokens(result)


async def resolve_local_signin(
    info: Info[GraphQLContext, None], email: str, password: str
) -> AuthPayload:
    """Sign in with email/password. REST twin: POST /auth/local/signin."""
    _charge_auth_rate_limit(info)
    body = build_input(
        auth_api.LocalAuthRequest, {"email": email, "password": password}
    )
    try:
        result = await auth_api.local_signin(body, _request(info), info.context.db)
    except HTTPException as exc:
        challenge = _challenge_payload(exc)
        if challenge is not None:
            return challenge
        raise map_http_error(exc)
    return _payload_from_tokens(result)


async def resolve_firebase_signin(
    info: Info[GraphQLContext, None], id_token: str
) -> AuthPayload:
    """Exchange a Firebase ID token. REST twin: POST /auth/firebase."""
    _charge_auth_rate_limit(info)
    body = build_input(auth_api.FirebaseAuthRequest, {"id_token": id_token})
    try:
        user = await auth_api.firebase_login(body, info.context.db)
    except HTTPException as exc:
        challenge = _challenge_payload(exc)
        if challenge is not None:
            return challenge
        raise map_http_error(exc)
    return AuthPayload(
        access_token=None,
        refresh_token=None,
        token_type="bearer",
        user=User.from_dict(user),
        two_factor_required=False,
        challenge_token=None,
        setup_required=False,
    )


async def resolve_refresh_session(
    info: Info[GraphQLContext, None], refresh_token: str
) -> AuthPayload:
    """Rotate a refresh token. REST twin: POST /auth/refresh."""
    _charge_auth_rate_limit(info)
    body = build_input(auth_api.RefreshRequest, {"refresh_token": refresh_token})
    try:
        result = await auth_api.refresh(body, info.context.db)
    except HTTPException as exc:
        raise map_http_error(exc)
    return _payload_from_tokens(result)


async def resolve_logout(info: Info[GraphQLContext, None]) -> LogoutPayload:
    """Revoke the current session. REST twin: POST /auth/logout."""
    _charge_auth_rate_limit(info)
    ctx = info.context
    require_signed_in(ctx)
    try:
        await auth_api.logout(_request(info), ctx.user, ctx.db)
    except HTTPException as exc:
        raise map_http_error(exc)
    return LogoutPayload(success=True, revoked=None)


async def resolve_logout_all(info: Info[GraphQLContext, None]) -> LogoutPayload:
    """Revoke every session. REST twin: POST /auth/logout-all."""
    _charge_auth_rate_limit(info)
    ctx = info.context
    require_signed_in(ctx)
    require_api_key_scope("admin")
    try:
        result = await auth_api.logout_all(ctx.user, ctx.db)
    except HTTPException as exc:
        raise map_http_error(exc)
    return LogoutPayload(success=True, revoked=int(result.get("revoked") or 0))


async def resolve_two_factor_challenge(
    info: Info[GraphQLContext, None], challenge_token: str, code: str
) -> AuthPayload:
    """Second login step. REST twin: POST /auth/2fa/challenge."""
    _charge_auth_rate_limit(info)
    body = build_input(
        auth_api.TwoFactorChallengeRequest,
        {"challenge_token": challenge_token, "code": code},
    )
    try:
        result = await auth_api.twofa_challenge(body, _request(info), info.context.db)
    except HTTPException as exc:
        raise map_http_error(exc)
    return _payload_from_tokens(result)


async def resolve_two_factor_setup(
    info: Info[GraphQLContext, None], challenge_token: str | None = None
) -> TwoFactorSetupPayload:
    """Start TOTP setup. REST twin: POST /auth/2fa/setup."""
    _charge_auth_rate_limit(info)
    ctx = info.context
    body = build_input(
        auth_api.TwoFactorSetupRequest, {"challenge_token": challenge_token}
    )
    try:
        result = await auth_api.twofa_setup(body, _optional_user(ctx), ctx.db)
    except HTTPException as exc:
        raise map_http_error(exc)
    return TwoFactorSetupPayload(
        secret=str(result.get("secret") or ""),
        otpauth_url=str(result.get("otpauth_url") or ""),
        qr_svg_data_uri=str(result.get("qr_svg_data_uri") or ""),
    )


async def resolve_two_factor_verify_setup(
    info: Info[GraphQLContext, None],
    code: str,
    challenge_token: str | None = None,
) -> TwoFactorVerifySetupPayload:
    """Confirm TOTP setup. REST twin: POST /auth/2fa/verify-setup."""
    _charge_auth_rate_limit(info)
    ctx = info.context
    body = build_input(
        auth_api.TwoFactorVerifySetupRequest,
        {"code": code, "challenge_token": challenge_token},
    )
    try:
        result = await auth_api.twofa_verify_setup(
            body, _request(info), _optional_user(ctx), ctx.db
        )
    except HTTPException as exc:
        raise map_http_error(exc)
    user = result.get("user")
    return TwoFactorVerifySetupPayload(
        backup_codes=[str(c) for c in (result.get("backup_codes") or [])],
        access_token=result.get("access_token"),
        refresh_token=result.get("refresh_token"),
        user=User.from_dict(user) if user else None,
    )


async def resolve_two_factor_disable(
    info: Info[GraphQLContext, None], code: str
) -> TwoFactorDisablePayload:
    """Turn TOTP off. REST twin: POST /auth/2fa/disable."""
    _charge_auth_rate_limit(info)
    ctx = info.context
    require_signed_in(ctx)
    require_api_key_scope("admin")
    body = build_input(auth_api.TwoFactorDisableRequest, {"code": code})
    try:
        result = await auth_api.twofa_disable(body, ctx.user, ctx.db)
    except HTTPException as exc:
        raise map_http_error(exc)
    return TwoFactorDisablePayload(message=str(result.get("message") or ""))


async def resolve_two_factor_regenerate_backup_codes(
    info: Info[GraphQLContext, None],
) -> BackupCodesPayload:
    """Fresh backup codes. REST twin: POST /auth/2fa/backup-codes/regenerate."""
    _charge_auth_rate_limit(info)
    ctx = info.context
    require_signed_in(ctx)
    require_api_key_scope("admin")
    try:
        result = await auth_api.twofa_regenerate_backup_codes(ctx.user, ctx.db)
    except HTTPException as exc:
        raise map_http_error(exc)
    return BackupCodesPayload(
        backup_codes=[str(c) for c in (result.get("backup_codes") or [])]
    )
