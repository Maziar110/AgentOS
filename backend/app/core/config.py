"""Application configuration via environment variables."""

import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.secrets_gen import ensure_generated_secrets


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Project
    PROJECT_NAME: str = "AgentOS Studio"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Run mode: "shared" (Firebase + multi-user, the default), "local"
    # (single-user on this machine: synthetic local user, SQLite storage,
    # no Firebase project needed), "demo" (public demo: guest role on,
    # demo workspace seeded, registration open) or "server" (self-hosted
    # multi-user: first-admin setup, registration closed after setup
    # unless opened). LOCAL_MODE=1 is shorthand for local.
    AGENTOS_MODE: str = "shared"
    LOCAL_MODE: bool = False

    # Auth mode override: "" (auto from AGENTOS_MODE), "local" (no login),
    # "first-admin" (first user via setup becomes admin, registration
    # closes after setup unless AGENTOS_REGISTRATION_OPEN=1) or "shared"
    # (Firebase multi-user, FIRST_SUPERUSER_EMAIL names the admin).
    # SSO is an additional login method, not an auth mode: a generic
    # OpenID Connect provider (Keycloak, Authentik, Okta, Google, any
    # OIDC IdP) configured below. When enabled and configured, the login
    # page offers "Sign in with SSO" next to Firebase/local sign-in, and
    # first SSO login creates (or links) the account by email. Setting
    # AGENTOS_AUTH_MODE="sso" is still invalid: SSO adds a login path,
    # it does not replace the auth mode.
    AGENTOS_AUTH_MODE: str = ""

    # Generic OIDC SSO (env wins, else the Admin UI / config file /
    # mode default for the non-secret fields - see deployment.py).
    # The client secret is env-only: it is never stored in the DB and
    # never returned by any API, like DATABASE_URL and the S3 secret.
    AGENTOS_SSO_ENABLED: bool | None = None
    AGENTOS_SSO_ISSUER_URL: str = ""
    AGENTOS_SSO_CLIENT_ID: str = ""
    AGENTOS_SSO_CLIENT_SECRET: str = ""
    AGENTOS_SSO_SCOPES: str = ""
    AGENTOS_SSO_DISPLAY_NAME: str = ""

    # Require two-factor auth for every account at next sign-in.
    # Env wins, else the Admin UI / config file / mode default.
    AGENTOS_REQUIRE_2FA: bool | None = None

    # Bind host. "" means auto: 127.0.0.1 in local mode, 0.0.0.0
    # otherwise. Local mode refuses 0.0.0.0 without auth unless
    # AGENTOS_PUBLIC_UNAUTHENTICATED_I_UNDERSTAND_THE_RISK=true is set
    # explicitly (see validate_local_mode_bind).
    AGENTOS_HOST: str = ""
    AGENTOS_PUBLIC_UNAUTHENTICATED_I_UNDERSTAND_THE_RISK: bool = False

    # Canonical public origin of this deployment, e.g.
    # "https://agentos.example.com". Empty means derive it from the
    # incoming request (request.base_url) or window.location.origin in
    # the browser. Anything that must build an absolute URL (sitemap,
    # robots.txt) reads this one value; never hardcode a production
    # domain in code, HTML or static files.
    AGENTOS_PUBLIC_URL: str = ""

    # Subpath hosting: serve the app under a prefix, e.g. "/agentos".
    # Passed to uvicorn as --root-path by backend/entrypoint.sh (and
    # render.yaml); FastAPI reads it from the server. Do not hardcode
    # root_path in FastAPI() - that is deprecated as of FastAPI 0.146.
    # The SPA itself uses absolute asset paths, so a subpath deploy
    # serves the API and docs correctly but the SPA needs a matching
    # frontend base to load under the prefix (see docs/DEPLOYMENT.md).
    ROOT_PATH: str = ""

    # First-run setup gate (Dify INIT_PASSWORD / Grist boot-key pattern):
    # the token that unlocks /setup. AGENTOS_SETUP_TOKEN wins, else
    # AGENTOS_INIT_PASSWORD, else a generated token printed in the logs.
    AGENTOS_SETUP_TOKEN: str = ""
    AGENTOS_INIT_PASSWORD: str = ""

    # Headless admin bootstrap (Open WebUI WEBUI_ADMIN_* pattern): when
    # set, first boot nominates this email as admin, closes signup and
    # marks setup complete - no wizard. The password lives in Firebase,
    # not here: AGENTOS_ADMIN_PASSWORD is deliberately NOT a setting (see
    # main.py startup validation, which refuses it with an explanation).
    AGENTOS_ADMIN_EMAIL: str = ""
    AGENTOS_ADMIN_NAME: str = ""

    # Persistent config escape hatch (Open WebUI ENABLE_PERSISTENT_CONFIG):
    # true (default) means Admin-UI settings live in the DB and win over
    # unset env vars; false means env vars are authoritative and Admin-UI
    # edits are NOT saved (PATCH answers 400 saying so).
    AGENTOS_ENABLE_PERSISTENT_CONFIG: bool = True
    # Lock-out recovery (Open WebUI RESET_CONFIG_ON_START): true wipes the
    # stored deployment settings once at startup, then the operator must
    # unset it. One-shot by design.
    AGENTOS_RESET_SETTINGS_ON_START: bool = False

    # Optional YAML config file (repo-root agentos.config.yaml by
    # default when present; AGENTOS_CONFIG_FILE overrides the path).
    # Same keys as the AGENTOS_* env vars below, in snake_case.
    # Precedence: env var > config file > admin settings (stored in the
    # DB, changed from the Admin UI) > mode default.
    AGENTOS_CONFIG_FILE: str = ""

    # Deployment toggles. None means "not set here" - the config file,
    # admin settings, then the mode default decide. Set one explicitly
    # (env or file) to lock it: the Admin UI shows it as env/file-locked.
    AGENTOS_GUEST_ENABLED: bool | None = None
    AGENTOS_DEMO_ENABLED: bool | None = None
    AGENTOS_REGISTRATION_OPEN: bool | None = None
    AGENTOS_GALLERY_PUBLIC: bool | None = None
    AGENTOS_DEFAULT_PROVIDER: str = ""
    AGENTOS_DEFAULT_MODEL: str = ""
    AGENTOS_DEMO_BUDGET_MONTHLY_USD: float | None = None
    AGENTOS_DEMO_BUDGET_DAILY_USD: float | None = None
    AGENTOS_GUEST_CHAT_PER_MINUTE: int | None = None
    AGENTOS_GUEST_CHAT_PER_HOUR: int | None = None

    # Outbound email (SMTP) for the send-email builtin and the Deliver
    # node email channel. Off unless SMTP_HOST is set; nothing sends
    # mail when it is unset. The password is env-only: it is never
    # stored in the DB and never returned by any API, like DATABASE_URL
    # and the S3 secret.
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SMTP_USE_TLS: bool = True

    @property
    def smtp_configured(self) -> bool:
        """True when outbound email has an SMTP host to send through."""
        return bool((self.SMTP_HOST or "").strip())

    # Storage backend: "firestore" | "sqlite" | "sql" | "postgres" |
    # "mysql" | "mongo". Empty means auto: sqlite in local mode,
    # firestore otherwise. Env wins, else the "storage_backend" key in
    # agentos.yaml, else auto (see effective_storage_backend). The choice
    # is boot-time only: switching backends never migrates data (use
    # backend/scripts/migrate_storage.py), so it is not an Admin UI toggle.
    STORAGE_BACKEND: str = ""
    # SQLite file for local mode (default backend/data/agentos.db). Relative
    # paths resolve against the backend/ directory.
    SQLITE_PATH: str = ""
    # Connection string for the SQL backends ("sql" / "postgres" / "mysql"):
    # postgres://user:pass@host:5432/db, mysql+pymysql://..., or a sqlite
    # file URL. Env only: it holds a password, like every other secret.
    # Required when STORAGE_BACKEND is a SQL backend.
    DATABASE_URL: str = ""
    # MongoDB connection string and database for STORAGE_BACKEND=mongo.
    # Env only, same reason as DATABASE_URL.
    MONGODB_URI: str = ""
    MONGODB_DATABASE: str = "agentos"

    # Firebase & Google Cloud
    # No hardcoded default: a Firebase project id is required only when the
    # Firestore backend / Firebase auth is actually used (see
    # require_firebase_project_id); local mode never needs one.
    FIREBASE_PROJECT_ID: str = ""
    FIREBASE_USER_EMAIL: str = ""
    FIREBASE_CLIENT_ID: str = ""
    FIREBASE_REFRESH_TOKEN: str = ""
    FIREBASE_ACCESS_TOKEN: str = ""
    FIREBASE_CLIENT_EMAIL: str = ""
    FIREBASE_PRIVATE_KEY: str = ""
    GOOGLE_APPLICATION_CREDENTIALS: str = ""

    # Production-grade Firebase auth: paste the entire service-account JSON
    # (Firebase Console → Project settings → Service accounts → Generate new
    # private key). When set, it is used FIRST - above the refresh-token path.
    FIREBASE_SERVICE_ACCOUNT_JSON: str = ""

    # Transparent reverse-proxy target for the Firebase auth sign-in helpers
    # (/__/auth, /__/firebase). Defaults to <project>.firebaseapp.com. Serving
    # them SAME-origin on the app domain is Firebase's documented fix for
    # browsers that block third-party storage (Safari ITP etc.) breaking
    # Google sign-in - see app/core/auth_proxy.py.
    FIREBASE_AUTH_PROXY_TARGET: str = ""

    # Firebase web config, served at runtime via /config.js (see main.py).
    # These are public client values, not secrets: the built frontend used
    # to read them from VITE_* build args, which meant a Heroku deploy
    # baked empty values into the bundle and Google sign-in never worked.
    # Runtime config fixes that without baking anything into the image.
    VITE_FIREBASE_API_KEY: str = ""
    VITE_FIREBASE_AUTH_DOMAIN: str = ""
    VITE_FIREBASE_PROJECT_ID: str = ""
    VITE_FIREBASE_STORAGE_BUCKET: str = ""
    VITE_FIREBASE_MESSAGING_SENDER_ID: str = ""
    VITE_FIREBASE_APP_ID: str = ""
    VITE_API_URL: str = ""

    # Security
    SECRET_KEY: str = "change-me-in-production-use-a-real-secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # LLM Provider defaults. DEFAULT_LLM_PROVIDER is the raw provider
    # default (owned by the provider work, T18); the default *model* has
    # no field here on purpose - deployment.resolve_default_model is the
    # one resolver, reading AGENTOS_DEFAULT_MODEL / file / saved /
    # mode default in that order. A second default here would drift.
    DEFAULT_LLM_PROVIDER: str = "openai"

    # AgentRouter (DeepSeek V4 proxy). No hardcoded default: the proxy
    # is the operator's own infrastructure, so a self-hoster must set
    # AGENTROUTER_BASE_URL to their proxy URL (and AGENTROUTER_API_KEY
    # to its key). When the base URL is empty the AgentRouter provider
    # is simply not seeded from env - nothing silently depends on a
    # proxy the operator does not control.
    AGENTROUTER_API_KEY: str = ""
    AGENTROUTER_BASE_URL: str = ""

    # Major LLM provider API keys (auto-seed on startup when set)
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    GOOGLE_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    MISTRAL_API_KEY: str = ""
    CEREBRAS_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    XAI_API_KEY: str = ""
    COHERE_API_KEY: str = ""
    PERPLEXITY_API_KEY: str = ""
    TOGETHER_API_KEY: str = ""
    FIREWORKS_API_KEY: str = ""
    DEEPINFRA_API_KEY: str = ""
    HUGGINGFACE_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    NVIDIA_API_KEY: str = ""
    NOVITA_API_KEY: str = ""
    SAMBANOVA_API_KEY: str = ""
    HYPERBOLIC_API_KEY: str = ""
    DATABRICKS_HOST: str = ""
    DATABRICKS_TOKEN: str = ""
    DIGITALOCEAN_ACCESS_TOKEN: str = ""
    MOONSHOT_API_KEY: str = ""
    VENICE_API_KEY: str = ""
    POOLSIDE_API_KEY: str = ""
    IOINTELLIGENCE_API_KEY: str = ""
    NEBIUS_API_KEY: str = ""
    SCALEWAY_API_KEY: str = ""
    OVHCLOUD_API_KEY: str = ""
    SNOWFLAKE_ACCOUNT: str = ""
    SNOWFLAKE_CORTEX_PAT: str = ""
    HELICONE_API_KEY: str = ""
    MODAL_PROXY_TOKEN: str = ""
    BASETEN_API_KEY: str = ""
    CORTECS_API_KEY: str = ""
    LLAMA_API_KEY: str = ""
    OLLAMA_API_KEY: str = ""
    OPENCODE_API_KEY: str = ""
    UPSTAGE_API_KEY: str = ""
    SILICONFLOW_API_KEY: str = ""
    DASHSCOPE_API_KEY: str = ""
    TENCENT_API_KEY: str = ""
    XIAOMI_API_KEY: str = ""
    ZHIPU_API_KEY: str = ""
    STEPFUN_API_KEY: str = ""
    FRIENDLI_TOKEN: str = ""
    CRUSOE_API_KEY: str = ""
    HETZNER_API_KEY: str = ""
    VULTR_API_KEY: str = ""
    MEGANOVA_API_KEY: str = ""
    CHUTES_API_KEY: str = ""
    CLARIFAI_PAT: str = ""
    KILO_API_KEY: str = ""
    ABACUS_API_KEY: str = ""
    AI_302_API_KEY: str = ""
    ANYAPI_API_KEY: str = ""
    REGOLO_API_KEY: str = ""
    REQUESTY_API_KEY: str = ""
    ZENMUX_API_KEY: str = ""
    SARVAM_API_KEY: str = ""
    SCX_API_KEY: str = ""
    INFERENCE_API_KEY: str = ""
    GITHUB_TOKEN: str = ""
    GITLAB_TOKEN: str = ""
    WATSONX_AI_APIKEY: str = ""
    WATSONX_AI_PROJECT_ID: str = ""
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = ""
    AWS_BEARER_TOKEN_BEDROCK: str = ""

    # Storage
    ARTIFACT_STORAGE_PATH: str = "./data/artifacts"
    WORKSPACE_STORAGE_PATH: str = "./data/workspaces"

    # Object storage: local disk (default) or any S3-compatible bucket.
    # Env names follow Open WebUI (STORAGE_PROVIDER, S3_ENDPOINT_URL, ...),
    # the set operators already know. S3_SECRET_ACCESS_KEY is a secret: it
    # is never returned by any API; the Admin UI value is stored encrypted.
    STORAGE_PROVIDER: str = "local"
    S3_ENDPOINT_URL: str = ""
    S3_BUCKET_NAME: str = ""
    S3_REGION_NAME: str = "us-east-1"
    S3_ACCESS_KEY_ID: str = ""
    S3_SECRET_ACCESS_KEY: str = ""
    S3_ADDRESSING_STYLE: str = "auto"
    S3_KEY_PREFIX: str = "agentos/"

    # Frontend static build (served at / when present - single-service deploy)
    FRONTEND_DIST: str = ""

    # Encryption
    ENCRYPTION_KEY: str = "change-me-in-production-32bytes-long-key!"

    # OpenTelemetry trace export (T21, G20): off by default. The toggle
    # is a deployment setting (otel_enabled, env OTEL_ENABLED, see
    # app/core/deployment.py); the collector endpoint is env-only
    # (OTEL_EXPORTER_OTLP_ENDPOINT, read straight from os.environ in
    # app/services/otel_export.py), never stored in the DB or returned
    # by any API, because it may point at a collector that needs
    # credentials (via OTEL_EXPORTER_OTLP_HEADERS). The endpoint has no
    # field here on purpose: a Settings field would snapshot it at boot
    # and suggest it is a normal setting. None here means "not set":
    # the config file, saved value, then mode default (False) decide.
    OTEL_ENABLED: bool | None = None

    # First superuser - their Firestore user doc is flagged is_superuser on
    # first Firebase authentication (no password stored server-side).
    FIRST_SUPERUSER_EMAIL: str = ""

    # Error tracking (Sentry) - when set, unhandled exceptions are reported
    # with stack traces. Leave empty to disable (no-op in local dev).
    SENTRY_DSN: str = ""
    SENTRY_TRACES_SAMPLE_RATE: float = 0.1

    # CSP extensions - extra hosts the SPA may need to reach (e.g. a
    # self-hosted analytics script). The strict CSP defaults already allow
    # Google Fonts, Firebase Auth/Storage and Sentry ingest; add any other
    # first-party script/connect host here (space-separated).
    CSP_EXTRA_SCRIPT_SRC: str = ""
    CSP_EXTRA_CONNECT_SRC: str = ""

    # Rate limiting (per-IP sliding window)
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_AUTH_PER_MIN: int = 20
    RATE_LIMIT_CHAT_PER_MIN: int = 60
    RATE_LIMIT_DEFAULT_PER_MIN: int = 300
    RATE_LIMIT_GRAPHQL_PER_MIN: int = 300

    # Workflow scheduler (cron triggers, runs in-process while the service is up)
    SCHEDULER_ENABLED: bool = True
    SCHEDULER_INTERVAL_SECONDS: int = 60

    # Hard cap (seconds) on each startup warmup (model-registry seed, Firebase
    # cert cache, orphan reaper). Warmups run in background worker threads and
    # are abandoned when they exceed this - a dead/expired Firebase credential
    # (gRPC retries for minutes) must NEVER block the server from binding its
    # port, or Render marks the deploy "Timed out" (port scan timeout).
    STARTUP_WARMUP_TIMEOUT_SECONDS: float = 10.0

    # MCP protocol server (external MCP clients connect at /mcp)
    MCP_ENABLED: bool = True
    # Optional shared secret for MCP HTTP auth (when unset, API keys are used)
    MCP_ACCESS_TOKEN: str = ""

    # Custom MCP servers, stdio transport: off by default (a hosted
    # multi-tenant server cannot safely spawn user processes per tenant).
    # An operator enables it explicitly and lists the commands that may
    # run, e.g. AGENTOS_MCP_STDIO_ALLOWED_COMMANDS=npx,uvx.
    AGENTOS_MCP_STDIO_ENABLED: bool = False
    AGENTOS_MCP_STDIO_ALLOWED_COMMANDS: str = ""

    # Key provider for encrypted credentials (Dify KEY_PROVIDER_TYPE
    # pattern): "local" (Fernet, derived from ENCRYPTION_KEY) today. A
    # vault backend registers in app/services/key_provider.py; an unknown
    # value fails fast at startup, never silently falls back to local.
    AGENTOS_KEY_PROVIDER_TYPE: str = "local"

    # ─── Derived mode helpers ──────────────────────────────────────

    @property
    def mode(self) -> str:
        """Normalized run mode: shared | local | demo | server."""
        mode = (self.AGENTOS_MODE or "shared").strip().lower()
        if self.LOCAL_MODE:
            return "local"
        if mode not in ("shared", "local", "demo", "server"):
            raise ValueError(
                f"Invalid AGENTOS_MODE {mode!r}: use 'shared', 'local', 'demo' or 'server'"
            )
        return mode

    @property
    def is_local_mode(self) -> bool:
        """True when running single-user local mode."""
        return self.mode == "local"

    @property
    def is_demo_mode(self) -> bool:
        """True when running the public demo (guest role on)."""
        return self.mode == "demo"

    @property
    def is_server_mode(self) -> bool:
        """True when running self-hosted multi-user (first-admin setup)."""
        return self.mode == "server"

    @property
    def effective_auth_mode(self) -> str:
        """'local' | 'first-admin' | 'shared'.

        SSO is not an auth mode: it is an extra login path on top of the
        mode, configured with AGENTOS_SSO_* (see app/services/sso.py).
        """
        override = (self.AGENTOS_AUTH_MODE or "").strip().lower()
        if override:
            if override not in ("local", "first-admin", "shared"):
                raise ValueError(
                    f"Invalid AGENTOS_AUTH_MODE {override!r}: use 'local', "
                    "'first-admin' or 'shared'. SSO is configured with "
                    "AGENTOS_SSO_ENABLED / AGENTOS_SSO_ISSUER_URL, not as "
                    "an auth mode."
                )
            return override
        if self.is_local_mode:
            return "local"
        if self.is_server_mode:
            return "first-admin"
        return "shared"

    @property
    def bind_host(self) -> str:
        """Host the server binds: explicit AGENTOS_HOST, else loopback in
        local mode and 0.0.0.0 otherwise."""
        configured = (self.AGENTOS_HOST or "").strip()
        if configured:
            return configured
        return "127.0.0.1" if self.is_local_mode else "0.0.0.0"

    @property
    def public_url(self) -> str:
        """Canonical public origin, no trailing slash, or "" when unset.

        Set AGENTOS_PUBLIC_URL to your deployment's public origin when
        it differs from what a request sees (or to pin it); otherwise
        callers derive the origin from the incoming request.
        """
        return (self.AGENTOS_PUBLIC_URL or "").strip().rstrip("/")

    @property
    def root_path(self) -> str:
        """Subpath prefix, e.g. "/agentos", or "" for root hosting.

        Normalized to a leading slash and no trailing slash; passed to
        uvicorn as --root-path by backend/entrypoint.sh.
        """
        path = (self.ROOT_PATH or "").strip()
        if not path:
            return ""
        if not path.startswith("/"):
            path = "/" + path
        return path.rstrip("/") or ""

    def validate_local_mode_bind(self) -> None:
        """Refuse an unauthenticated public bind in local mode.

        Local mode has no login at all, so it is only safe on loopback.
        Binding 0.0.0.0 needs the explicit risk flag - the same rule
        Open WebUI documents for WEBUI_AUTH=False and n8n/Langflow
        document for auto-login. Call at startup, before serving.
        """
        if self.is_local_mode and self.bind_host == "0.0.0.0":
            if not self.AGENTOS_PUBLIC_UNAUTHENTICATED_I_UNDERSTAND_THE_RISK:
                raise RuntimeError(
                    "Refusing to run local mode on 0.0.0.0 without auth: "
                    "local mode has no login, so anyone on the network could "
                    "use it. Bind 127.0.0.1 (the default), or set "
                    "AGENTOS_PUBLIC_UNAUTHENTICATED_I_UNDERSTAND_THE_RISK=true "
                    "if you really mean to expose it."
                )

    @property
    def firebase_configured(self) -> bool:
        """True when a Firebase project id is set (Firebase auth usable)."""
        return bool((self.FIREBASE_PROJECT_ID or "").strip())

    @property
    def local_auth_enabled(self) -> bool:
        """True when email/password auth against this server is available.

        Local auth is the Firebase-less path: it is on when no Firebase
        project is configured (a Firebase-less install has no other login)
        or when the install runs first-admin (server) mode, where the
        operator may claim the admin with a local password instead of a
        Firebase sign-in. Shared mode with Firebase configured stays
        Firebase-only, so there is never a second login system by accident.
        """
        return (
            not self.firebase_configured
        ) or self.effective_auth_mode == "first-admin"

    @property
    def effective_storage_backend(self) -> str:
        """Storage backend name, resolved env > agentos.yaml > auto.

        Explicit ``STORAGE_BACKEND`` wins; else the ``storage_backend`` key
        in the config file (same precedence the deployment settings use);
        else sqlite in local mode and firestore otherwise. The Admin UI
        cannot change it: the settings doc lives in the store itself, so
        the store cannot be picked from the store (see deployment.py).
        """
        explicit = (self.STORAGE_BACKEND or "").strip().lower()
        if not explicit:
            try:
                from app.core import deployment

                explicit = (
                    str(deployment.load_config_file().get("storage_backend") or "")
                    .strip()
                    .lower()
                )
            except Exception:
                explicit = ""
        if explicit:
            if explicit not in (
                "sqlite",
                "firestore",
                "sql",
                "postgres",
                "postgresql",
                "mysql",
                "mongo",
                "mongodb",
            ):
                raise ValueError(
                    f"Invalid STORAGE_BACKEND {explicit!r}: use 'firestore', "
                    "'sqlite', 'sql', 'postgres', 'mysql' or 'mongo'"
                )
            if explicit == "postgresql":
                return "postgres"
            if explicit == "mongodb":
                return "mongo"
            return explicit
        return "sqlite" if self.is_local_mode else "firestore"

    @property
    def effective_database_url(self) -> str:
        """Connection string for the SQL backends (env only, holds a password)."""
        return (self.DATABASE_URL or "").strip()

    @property
    def effective_mongodb_uri(self) -> str:
        """Connection string for the Mongo backend (env only, holds a password).

        Falls back to DATABASE_URL when it is a mongodb:// URI, so an
        operator can set a single connection string for either backend.
        """
        uri = (self.MONGODB_URI or "").strip()
        if uri:
            return uri
        url = (self.DATABASE_URL or "").strip()
        if url.startswith("mongodb://") or url.startswith("mongodb+srv://"):
            return url
        return ""

    @property
    def sqlite_path(self) -> Path:
        """Filesystem path of the SQLite file used in local mode."""
        backend_dir = Path(__file__).resolve().parents[2]
        configured = (self.SQLITE_PATH or "").strip()
        if configured:
            path = Path(configured)
            if not path.is_absolute():
                path = backend_dir / path
            return path
        return backend_dir / "data" / "agentos.db"

    def require_firebase_project_id(self) -> str:
        """Return the Firebase project id or raise a clear error.

        Only call this on a code path that really needs Firebase (Firestore
        backend / Firebase token verification). Local mode never calls it,
        so local runs work with no Firebase project configured.
        """
        project_id = (self.FIREBASE_PROJECT_ID or "").strip()
        if project_id:
            return project_id
        raise RuntimeError(
            "FIREBASE_PROJECT_ID is not set. Set it to your Firebase project id "
            "to use Firestore / Firebase auth, or run in local mode "
            "(AGENTOS_MODE=local or LOCAL_MODE=1), which uses SQLite and "
            "needs no Firebase project."
        )


# First-run secret generation: replace the shipped placeholder SECRET_KEY /
# ENCRYPTION_KEY with strong random values persisted to backend/.env on a
# durable filesystem (never overwriting a real value). On an ephemeral host
# it raises a clear error instead of generating throwaway values, so a
# restart can never silently make stored provider keys undecryptable.
# Skipped under pytest so the test suite never writes to the checkout; the
# helper stays directly callable/testable.
if "pytest" not in sys.modules:
    ensure_generated_secrets()

settings = Settings()
