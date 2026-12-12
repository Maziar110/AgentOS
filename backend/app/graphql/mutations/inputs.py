"""GraphQL input types for the PR 7 mutations.

Each input mirrors its REST request body field for field, so a
resolver builds the same Pydantic model REST validates and hands
it to the same service function. Optional fields default to
``strawberry.UNSET``: the resolver only passes fields the client
actually sent, so Pydantic defaults apply on create and
``exclude_unset`` keeps untouched fields alone on update.
"""

from datetime import datetime

import strawberry
from strawberry import UNSET
from strawberry.scalars import JSON

from app.core.enums import PromptType as PromptTypeModel
from app.core.enums import SecretProvider as SecretProviderModel
from app.core.enums import ToolAuthType as ToolAuthTypeModel
from app.core.enums import ToolType as ToolTypeModel
from app.graphql.types.agent import AgentStatus
from app.graphql.types.telemetry import EventSeverity
from app.graphql.types.workflow import WorkflowStatus

PromptType = strawberry.enum(PromptTypeModel)
SecretProvider = strawberry.enum(SecretProviderModel)
ToolAuthType = strawberry.enum(ToolAuthTypeModel)
ToolType = strawberry.enum(ToolTypeModel)


# ─── Workspaces ─────────────────────────────────────────


@strawberry.input
class WorkspaceCreateInput:
    """Mirrors ``schemas/workspace.py`` ``WorkspaceCreate``."""

    name: str
    description: str | None = UNSET
    slug: str | None = UNSET


@strawberry.input
class WorkspaceUpdateInput:
    """Mirrors ``schemas/workspace.py`` ``WorkspaceUpdate``."""

    name: str | None = UNSET
    description: str | None = UNSET
    settings: JSON | None = UNSET


# ─── Agents ─────────────────────────────────────────────


@strawberry.input
class AgentCreateInput:
    """Mirrors ``schemas/agent.py`` ``AgentCreate``."""

    name: str
    description: str | None = UNSET
    system_prompt: str | None = UNSET
    prompt_id: str | None = UNSET
    prompt_version: int | None = UNSET
    model_provider: str | None = UNSET
    model_name: str | None = UNSET
    temperature: float | None = UNSET
    max_tokens: int | None = UNSET
    config: JSON | None = UNSET
    tool_ids: list[str] | None = UNSET
    save_output_as_artifact: bool | None = UNSET


@strawberry.input
class AgentUpdateInput:
    """Mirrors ``schemas/agent.py`` ``AgentUpdate``."""

    name: str | None = UNSET
    description: str | None = UNSET
    system_prompt: str | None = UNSET
    prompt_id: str | None = UNSET
    prompt_version: int | None = UNSET
    model_provider: str | None = UNSET
    model_name: str | None = UNSET
    temperature: float | None = UNSET
    max_tokens: int | None = UNSET
    config: JSON | None = UNSET
    tool_ids: list[str] | None = UNSET
    save_output_as_artifact: bool | None = UNSET
    status: AgentStatus | None = UNSET


# ─── Prompts ────────────────────────────────────────────


@strawberry.input
class PromptCreateInput:
    """Mirrors ``schemas/prompt.py`` ``PromptCreate``."""

    name: str
    slug: str | None = UNSET
    description: str | None = UNSET
    prompt_type: PromptType | None = UNSET
    is_public: bool | None = UNSET
    tags: list[str] | None = UNSET
    initial_content: str | None = UNSET


@strawberry.input
class PromptUpdateInput:
    """Mirrors ``schemas/prompt.py`` ``PromptUpdate``."""

    name: str | None = UNSET
    description: str | None = UNSET
    is_public: bool | None = UNSET
    tags: list[str] | None = UNSET


@strawberry.input
class PromptVersionCreateInput:
    """Mirrors ``schemas/prompt.py`` ``PromptVersionCreate``."""

    content: str
    template_variables: list[str] | None = UNSET
    commit_message: str | None = UNSET


# ─── Tools ──────────────────────────────────────────────


@strawberry.input
class ToolCreateInput:
    """Mirrors ``schemas/tool.py`` ``ToolCreate``."""

    name: str
    slug: str | None = UNSET
    description: str | None = UNSET
    tool_type: ToolType | None = UNSET
    schema_definition: JSON | None = UNSET
    parameters: JSON | None = UNSET
    retry_config: JSON | None = UNSET
    auth_type: ToolAuthType | None = UNSET
    auth_config: JSON | None = UNSET
    is_public: bool | None = UNSET
    tags: list[str] | None = UNSET
    source: str | None = UNSET


@strawberry.input
class ToolUpdateInput:
    """Mirrors ``schemas/tool.py`` ``ToolUpdate``."""

    name: str | None = UNSET
    description: str | None = UNSET
    source: str | None = UNSET
    schema_definition: JSON | None = UNSET
    parameters: JSON | None = UNSET
    retry_config: JSON | None = UNSET
    auth_type: ToolAuthType | None = UNSET
    auth_config: JSON | None = UNSET
    is_active: bool | None = UNSET
    tags: list[str] | None = UNSET


# ─── Secrets and API keys ───────────────────────────────


@strawberry.input
class SecretCreateInput:
    """Mirrors ``schemas/secret.py`` ``SecretCreate``.

    The value is write-only, never returned.
    """

    name: str
    slug: str | None = UNSET
    description: str | None = UNSET
    value: str
    provider: SecretProvider | None = UNSET
    environment: str | None = UNSET


@strawberry.input
class SecretUpdateInput:
    """Mirrors ``schemas/secret.py`` ``SecretUpdate``."""

    name: str | None = UNSET
    description: str | None = UNSET
    value: str | None = UNSET
    is_active: bool | None = UNSET


@strawberry.input
class ApiKeyCreateInput:
    """Mirrors ``schemas/user.py`` ``ApiKeyCreate``."""

    name: str
    scopes: list[str] | None = UNSET
    expires_at: datetime | None = UNSET


# ─── Orchestrators and teams (PR 8) ─────────────────────


@strawberry.input
class MemberInput:
    """One member agent of an orchestrator or a team.

    Mirrors ``api/orchestrators.py`` ``OrchestratorMemberIn`` and
    ``api/teams.py`` ``TeamMemberIn``: same three fields.
    """

    agent_id: str
    role: str
    description: str | None = UNSET


@strawberry.input
class OrchestratorCreateInput:
    """Mirrors ``api/orchestrators.py`` ``OrchestratorCreate``."""

    name: str
    description: str | None = UNSET
    supervisor_agent_id: str | None = UNSET
    members: list[MemberInput]
    strategy: str | None = UNSET
    max_handoffs: int | None = UNSET
    max_retries_per_member: int | None = UNSET


@strawberry.input
class OrchestratorUpdateInput:
    """Mirrors ``api/orchestrators.py`` ``OrchestratorUpdate``."""

    name: str | None = UNSET
    description: str | None = UNSET
    supervisor_agent_id: str | None = UNSET
    members: list[MemberInput] | None = UNSET
    strategy: str | None = UNSET
    max_handoffs: int | None = UNSET
    max_retries_per_member: int | None = UNSET


@strawberry.input
class TeamCreateInput:
    """Mirrors ``api/teams.py`` ``TeamCreate``."""

    name: str
    description: str | None = UNSET
    supervisor_agent_id: str
    members: list[MemberInput]
    routing_mode: str | None = UNSET
    max_handoffs: int | None = UNSET
    max_retries_per_member: int | None = UNSET


@strawberry.input
class TeamUpdateInput:
    """Mirrors ``api/teams.py`` ``TeamUpdate``."""

    name: str | None = UNSET
    description: str | None = UNSET
    supervisor_agent_id: str | None = UNSET
    members: list[MemberInput] | None = UNSET
    routing_mode: str | None = UNSET
    max_handoffs: int | None = UNSET
    max_retries_per_member: int | None = UNSET


# ─── Run schedules (PR 8) ───────────────────────────────


@strawberry.input
class ScheduleCreateInput:
    """Mirrors ``api/run_schedules.py`` ``ScheduleCreate``."""

    target_type: str
    target_id: str
    input: str
    schedule_type: str
    run_at: str | None = UNSET
    cron: str | None = UNSET
    timezone: str | None = UNSET


@strawberry.input
class ScheduleUpdateInput:
    """Mirrors ``api/run_schedules.py`` ``ScheduleUpdate``."""

    input: str | None = UNSET
    schedule_type: str | None = UNSET
    run_at: str | None = UNSET
    cron: str | None = UNSET
    timezone: str | None = UNSET
    enabled: bool | None = UNSET


# ─── Invites (PR 8) ─────────────────────────────────────


@strawberry.input
class InviteCreateInput:
    """Mirrors ``api/team.py`` ``InviteCreate``."""

    email: str
    role: str | None = UNSET


# ─── Providers (PR 8) ───────────────────────────────────


@strawberry.input
class ProviderConfigInput:
    """Mirrors ``schemas/mcp.py`` ``ProviderConfigCreate``.

    The key is write-only, never returned.
    """

    api_key: str
    base_url: str | None = UNSET
    default_model: str | None = UNSET
    display_name: str | None = UNSET
    config: JSON | None = UNSET


@strawberry.input
class FetchModelsInput:
    """Mirrors ``schemas/mcp.py`` ``FetchModelsRequest``.

    Key and URL ride in the body and are never stored.
    """

    api_key: str | None = UNSET
    base_url: str | None = UNSET


# ─── MCP servers (PR 8) ─────────────────────────────────


@strawberry.input
class McpServerCreateInput:
    """Mirrors ``schemas/mcp.py`` ``CustomMCPServerCreate``.

    Auth material is write-only, never returned.
    """

    name: str
    url: str | None = UNSET
    transport: str | None = UNSET
    auth_type: str | None = UNSET
    auth_token: str | None = UNSET
    headers: JSON | None = UNSET
    command: str | None = UNSET
    args: list[str] | None = UNSET
    env: JSON | None = UNSET
    timeout_seconds: int | None = UNSET


@strawberry.input
class McpServerUpdateInput:
    """Mirrors ``schemas/mcp.py`` ``CustomMCPServerUpdate``."""

    name: str | None = UNSET
    url: str | None = UNSET
    transport: str | None = UNSET
    auth_type: str | None = UNSET
    auth_token: str | None = UNSET
    headers: JSON | None = UNSET
    command: str | None = UNSET
    args: list[str] | None = UNSET
    env: JSON | None = UNSET
    timeout_seconds: int | None = UNSET
    enabled: bool | None = UNSET


# ─── Webhooks (PR 8) ────────────────────────────────────


@strawberry.input
class WebhookSubscriptionCreateInput:
    """Mirrors ``api/outbound_webhooks.py`` ``SubscriptionCreate``."""

    url: str
    events: list[str]


@strawberry.input
class WebhookTestInput:
    """Mirrors ``api/webhook_debugger.py`` ``WebhookTestRequest``."""

    url: str
    method: str | None = UNSET
    headers: JSON | None = UNSET
    body: str | None = UNSET


# ─── Budgets (PR 8) ─────────────────────────────────────


@strawberry.input
class BudgetUpdateInput:
    """Mirrors ``api/budgets.py`` ``BudgetUpdate``."""

    monthly_limit_usd: float | None = UNSET
    daily_limit_usd: float | None = UNSET
    alert_threshold_pct: int | None = UNSET
    hard_limit: bool | None = UNSET
    alert_webhook: str | None = UNSET
    per_agent_limits: JSON | None = UNSET
    per_user_limits: JSON | None = UNSET


# ─── Evaluations (PR 8) ─────────────────────────────────


@strawberry.input
class EvaluationSuiteCreateInput:
    """Mirrors ``api/evaluations.py`` ``EvalSuiteCreate``."""

    name: str
    description: str | None = UNSET
    test_cases: JSON | None = UNSET


@strawberry.input
class EvaluationTestCaseInput:
    """Mirrors ``api/evaluations.py`` ``TestCaseCreate``."""

    input: str
    expected_output: str | None = UNSET
    criteria: str | None = UNSET
    tags: list[str] | None = UNSET


@strawberry.input
class EvaluationRunCreateInput:
    """Mirrors ``api/evaluations.py`` ``EvalRunCreate``."""

    suite_id: str
    agent_id: str | None = UNSET
    model_name: str | None = UNSET


@strawberry.input
class EvaluationResultInput:
    """Mirrors ``api/evaluations.py`` ``EvalResultCreate``."""

    test_case_id: str
    input: str
    actual_output: str
    score: float
    judge_reasoning: str | None = UNSET
    passed: bool | None = UNSET


# ─── A/B tests (PR 8) ───────────────────────────────────


@strawberry.input
class AbTestCreateInput:
    """Mirrors ``api/ab_testing.py`` ``ABTestCreate``."""

    name: str
    description: str | None = UNSET
    prompt_id: str | None = UNSET
    variants: JSON | None = UNSET
    traffic_split: int | None = UNSET


@strawberry.input
class AbTestVariantUpdateInput:
    """Mirrors ``api/ab_testing.py`` ``VariantUpdate``."""

    name: str | None = UNSET
    content: str | None = UNSET
    is_control: bool | None = UNSET


@strawberry.input
class AbTestResultInput:
    """Mirrors ``api/ab_testing.py`` ``ABResultCreate``."""

    variant_id: str
    input: str
    output: str
    score: float | None = UNSET
    latency_ms: int | None = UNSET
    tokens_used: int | None = UNSET
    user_feedback: str | None = UNSET


# ─── Workflows (PR 8) ───────────────────────────────────


@strawberry.input
class WorkflowCreateInput:
    """Mirrors ``schemas/workflow.py`` ``WorkflowCreate``."""

    name: str
    description: str | None = UNSET
    dag_definition: JSON | None = UNSET
    trigger_type: str | None = UNSET
    trigger_config: JSON | None = UNSET
    schedule_cron: str | None = UNSET
    schedule_timezone: str | None = UNSET
    timeout_seconds: int | None = UNSET


@strawberry.input
class WorkflowUpdateInput:
    """Mirrors ``schemas/workflow.py`` ``WorkflowUpdate``."""

    name: str | None = UNSET
    description: str | None = UNSET
    dag_definition: JSON | None = UNSET
    trigger_type: str | None = UNSET
    trigger_config: JSON | None = UNSET
    status: WorkflowStatus | None = UNSET
    schedule_cron: str | None = UNSET
    schedule_timezone: str | None = UNSET
    timeout_seconds: int | None = UNSET


# ─── Artifacts (PR 8) ───────────────────────────────────


@strawberry.input
class ArtifactCreateInput:
    """Mirrors ``schemas/artifact.py`` ``ArtifactCreate``."""

    name: str
    content_type: str
    metadata: JSON | None = UNSET
    run_id: str | None = UNSET


@strawberry.input
class ArtifactUpdateInput:
    """Mirrors ``schemas/artifact.py`` ``ArtifactUpdate``."""

    name: str | None = UNSET
    metadata: JSON | None = UNSET


# ─── Runs and legacy executions (PR 8) ──────────────────


@strawberry.input
class ContinueRunInput:
    """Mirrors ``api/agent_runs.py`` ``ContinueRun``."""

    decision: str | None = UNSET
    edited_args: JSON | None = UNSET
    note: str | None = UNSET


@strawberry.input
class AgentExecutionCreateInput:
    """Mirrors ``schemas/agent.py`` ``AgentExecutionCreate``."""

    input_data: JSON | None = UNSET
    session_id: str | None = UNSET


# ─── Memory and telemetry (PR 8) ────────────────────────


@strawberry.input
class MemoryEntryCreateInput:
    """Mirrors ``schemas/memory.py`` ``MemoryEntryCreate``."""

    role: str | None = UNSET
    content: str
    metadata: JSON | None = UNSET
    memory_type: str | None = UNSET
    session_id: str | None = UNSET


@strawberry.input
class TelemetryEventCreateInput:
    """Mirrors ``schemas/telemetry.py`` ``TelemetryEventCreate``."""

    event_name: str
    event_type: str
    severity: EventSeverity | None = UNSET
    attributes: JSON | None = UNSET
    body: str | None = UNSET
    duration_ms: int | None = UNSET
    error_message: str | None = UNSET
    cost_usd: float | None = UNSET
    trace_id: str | None = UNSET
    span_id: str | None = UNSET


# ─── Admin and users (PR 8) ─────────────────────────────


@strawberry.input
class AdminSettingsInput:
    """Mirrors ``api/admin.py`` ``DeploymentPatch``."""

    guest_enabled: bool | None = UNSET
    demo_enabled: bool | None = UNSET
    registration_open: bool | None = UNSET
    gallery_public: bool | None = UNSET
    default_provider: str | None = UNSET
    default_model: str | None = UNSET
    demo_budget_monthly_usd: float | None = UNSET
    demo_budget_daily_usd: float | None = UNSET
    guest_chat_per_minute: int | None = UNSET
    guest_chat_per_hour: int | None = UNSET
    password_min_length: int | None = UNSET
    session_timeout_hours: int | None = UNSET
    max_sessions_per_user: int | None = UNSET
    allow_user_provider_keys: bool | None = UNSET
    artifact_max_size_mb: int | None = UNSET
    telemetry_retention_days: int | None = UNSET
    audit_retention_days: int | None = UNSET
    instance_name: str | None = UNSET
    instance_tagline: str | None = UNSET
    demo_reset_enabled: bool | None = UNSET
    sso_enabled: bool | None = UNSET
    sso_issuer_url: str | None = UNSET
    sso_client_id: str | None = UNSET
    sso_scopes: str | None = UNSET
    sso_display_name: str | None = UNSET
    require_2fa: bool | None = UNSET


@strawberry.input
class StorageSettingsInput:
    """Mirrors ``api/admin.py`` ``StoragePatch``.

    The secret is write-only, never returned.
    """

    provider: str | None = UNSET
    endpoint_url: str | None = UNSET
    bucket: str | None = UNSET
    region: str | None = UNSET
    access_key_id: str | None = UNSET
    secret: str | None = UNSET
    addressing_style: str | None = UNSET
    key_prefix: str | None = UNSET
    secret: str | None = UNSET


@strawberry.input
class UserUpdateInput:
    """Mirrors ``schemas/user.py`` ``UserUpdate``."""

    email: str | None = UNSET
    full_name: str | None = UNSET
    avatar_url: str | None = UNSET


# ─── First-run setup ────────────────────────────────────


@strawberry.input
class SetupSettingsInput:
    """Mirrors ``api/admin.py`` ``SetupSettings``."""

    guest_enabled: bool | None = UNSET
    demo_enabled: bool | None = UNSET
    registration_open: bool | None = UNSET
    gallery_public: bool | None = UNSET
    default_provider: str | None = UNSET
    default_model: str | None = UNSET
    demo_budget_monthly_usd: float | None = UNSET
    demo_budget_daily_usd: float | None = UNSET
    guest_chat_per_minute: int | None = UNSET
    guest_chat_per_hour: int | None = UNSET
    password_min_length: int | None = UNSET
    session_timeout_hours: int | None = UNSET
    max_sessions_per_user: int | None = UNSET
    allow_user_provider_keys: bool | None = UNSET
    artifact_max_size_mb: int | None = UNSET
    telemetry_retention_days: int | None = UNSET
    audit_retention_days: int | None = UNSET
    instance_name: str | None = UNSET
    instance_tagline: str | None = UNSET
    demo_reset_enabled: bool | None = UNSET
    sso_enabled: bool | None = UNSET
    sso_issuer_url: str | None = UNSET
    sso_client_id: str | None = UNSET
    sso_scopes: str | None = UNSET
    sso_display_name: str | None = UNSET
    require_2fa: bool | None = UNSET


@strawberry.input
class CompleteSetupInput:
    """Mirrors ``api/admin.py`` ``SetupRequest``.

    The setup token, Firebase ID token and local admin password are
    write-only inputs, same as the REST body; none is ever returned.
    """

    admin_email: str
    admin_name: str | None = UNSET
    mode: str | None = UNSET
    settings: SetupSettingsInput | None = UNSET
    setup_token: str | None = UNSET
    id_token: str | None = UNSET
    admin_password: str | None = UNSET


# ─── Demo chat ──────────────────────────────────────────


@strawberry.input
class DemoChatMessageInput:
    """One demo chat message. Roles are checked in the handler,
    exactly as REST: only user and assistant pass."""

    role: str
    content: str
