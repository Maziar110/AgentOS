"""GraphQL schema for AgentOS.

PR 6 adds every remaining read on top of PR 5: orchestrators and
teams, prompts (with versions and renderPrompt), tools (plus
mcpTools and the separate McpTool type), memory, workflows,
artifacts metadata, gallery, providers, MCP gateway reads,
budgets, evaluations, A/B tests, secrets and API key metadata,
invites and members, schedules, webhook subscriptions and logs,
settings reads, the guest-readable demoWorkspace, and the read
side of auth (ssoConfig, twoFactorStatus, users). No business
logic lives in resolvers: they call the same services REST calls.

PR 7 adds the first mutations: workspace and agent CRUD, publish
and unpublish, prompt create/update/version/rollback, tool
create/update/delete/execute, secret create/update/delete, and
API key create/delete.

PR 8 adds every remaining mutation: orchestrators, teams,
schedules, invites and members, providers, MCP servers,
webhooks, budgets, evaluations, A/B tests, workflows,
artifacts metadata, gallery clone, run cancel/continue, legacy
executions, memory, telemetry, admin settings and storage, and
users. completeSetup was left out then because the setup gate
returned 409 on /graphql until first-admin setup completed.

Phase 1 adds the auth, setup and demo mutations (localSignin,
localSignup, firebaseSignin, refreshSession, logout, logoutAll,
the twoFactor* set, completeSetup, demoChat, seedDemo,
resetDemo). The setup gate lets setupStatus and completeSetup
through pre-setup and nothing else.

External invocation: GraphQL is the surface outside clients use
to invoke AgentOS with an API key (runAgent, runOrchestrator,
runTeam, invokeMcpTool, plus the runs and run polling queries).
Internal frontend-backend REST stays as it is. Introspection is
open to signed-in and API-key callers so an external AI can
discover the schema; guests stay blocked.

PR 10 hardens the endpoint: a depth cap
(``QueryDepthLimiter``, max depth 10) and a complexity budget
(``QueryComplexityLimiter``, max cost 5000, both in
``app/graphql/limits.py``), a ``graphql`` scope in the rate limiter,
and ``docs/GRAPHQL.md``. No fields change, so the schema snapshot
is frozen, not regenerated.
"""

import strawberry
from strawberry.extensions import QueryDepthLimiter
from strawberry.scalars import JSON
from strawberry.schema.config import StrawberryConfig
from strawberry.types import Info

from app.core.config import settings
from app.graphql.context import GraphQLContext
from app.graphql.extensions import (
    AuthenticatedIntrospectionExtension,
    QuotaErrorExtension,
)
from app.graphql.limits import (
    MAX_QUERY_COMPLEXITY,
    MAX_QUERY_DEPTH,
    QueryComplexityLimiter,
    log_query_depths,
)
from app.graphql.mutations import (
    resolve_accept_invite,
    resolve_add_evaluation_result,
    resolve_add_evaluation_test_case,
    resolve_approve_workflow_execution,
    resolve_cancel_agent_execution,
    resolve_cancel_invite,
    resolve_cancel_run,
    resolve_complete_setup,
    resolve_cancel_workflow_execution,
    resolve_clear_session_memory,
    resolve_clone_gallery_agent,
    resolve_complete_evaluation_run,
    resolve_consolidate_memory,
    resolve_continue_run,
    resolve_run_agent,
    resolve_run_orchestrator,
    resolve_run_team,
    resolve_create_ab_test,
    resolve_create_agent,
    resolve_create_agent_execution,
    resolve_create_api_key,
    resolve_create_artifact,
    resolve_create_evaluation_run,
    resolve_create_evaluation_suite,
    resolve_create_invite,
    resolve_create_mcp_server,
    resolve_create_orchestrator,
    resolve_create_prompt,
    resolve_create_prompt_version,
    resolve_create_run_schedule,
    resolve_create_secret,
    resolve_create_team,
    resolve_create_tool,
    resolve_create_webhook_subscription,
    resolve_create_workflow,
    resolve_create_workflow_webhook_token,
    resolve_create_workspace,
    resolve_demo_chat,
    resolve_decline_invite,
    resolve_delete_agent,
    resolve_delete_api_key,
    resolve_delete_artifact,
    resolve_delete_current_user,
    resolve_delete_mcp_marketplace_entry,
    resolve_delete_mcp_server,
    resolve_delete_memory_entry,
    resolve_delete_orchestrator,
    resolve_delete_prompt,
    resolve_delete_provider_config,
    resolve_delete_run_schedule,
    resolve_delete_secret,
    resolve_delete_team,
    resolve_delete_tool,
    resolve_delete_user,
    resolve_delete_webhook_subscription,
    resolve_delete_workflow,
    resolve_delete_workspace,
    resolve_delete_workspace_provider_override,
    resolve_disable_mcp_server,
    resolve_enable_mcp_server,
    resolve_invoke_mcp_tool,
    resolve_execute_evaluation_run,
    resolve_execute_tool,
    resolve_execute_workflow,
    resolve_firebase_signin,
    resolve_fetch_provider_models,
    resolve_fetch_workspace_provider_models,
    resolve_pause_agent_execution,
    resolve_pause_workflow_execution,
    resolve_publish_agent,
    resolve_put_provider_config,
    resolve_put_workspace_provider_override,
    resolve_local_signin,
    resolve_local_signup,
    resolve_logout,
    resolve_logout_all,
    resolve_record_ab_test_result,
    resolve_record_telemetry_event,
    resolve_refresh_session,
    resolve_refresh_mcp_server,
    resolve_reset_demo,
    resolve_reset_user_two_factor,
    resolve_resume_agent_execution,
    resolve_resume_workflow_execution,
    resolve_retry_failed_webhook_deliveries,
    resolve_retry_webhook_delivery,
    resolve_retry_webhook_log,
    resolve_rollback_prompt_version,
    resolve_rotate_webhook_secret,
    resolve_run_schedule_now,
    resolve_run_single_node,
    resolve_seed_demo,
    resolve_seed_mcp_models,
    resolve_start_ab_test,
    resolve_start_agent_execution,
    resolve_start_workflow_execution,
    resolve_stop_ab_test,
    resolve_store_memory,
    resolve_test_mcp_server,
    resolve_two_factor_challenge,
    resolve_two_factor_disable,
    resolve_two_factor_regenerate_backup_codes,
    resolve_two_factor_setup,
    resolve_two_factor_verify_setup,
    resolve_test_provider,
    resolve_test_storage_settings,
    resolve_test_webhook_debugger,
    resolve_test_workspace_provider,
    resolve_unpublish_agent,
    resolve_update_ab_test_variant,
    resolve_update_admin_settings,
    resolve_update_agent,
    resolve_update_artifact,
    resolve_update_budget,
    resolve_update_mcp_server,
    resolve_update_member_role,
    resolve_update_orchestrator,
    resolve_update_prompt,
    resolve_update_run_schedule,
    resolve_update_secret,
    resolve_update_storage_settings,
    resolve_update_team,
    resolve_update_tool,
    resolve_update_user,
    resolve_update_workflow,
    resolve_update_workspace,
    resolve_verify_mcp_server,
)
from app.graphql.mutations.admin import (
    CompleteSetupPayload,
    ResetUserTwoFactorPayload,
    StorageTestResult,
)
from app.graphql.mutations.auth import (
    AuthPayload,
    BackupCodesPayload,
    LogoutPayload,
    TwoFactorDisablePayload,
    TwoFactorSetupPayload,
    TwoFactorVerifySetupPayload,
)
from app.graphql.mutations.demo import DemoChatPayload, DemoSeedPayload
from app.graphql.mutations.agents import DeleteAgentPayload
from app.graphql.mutations.artifacts import DeleteArtifactPayload
from app.graphql.mutations.inputs import (
    AbTestCreateInput,
    AbTestResultInput,
    AbTestVariantUpdateInput,
    AdminSettingsInput,
    AgentCreateInput,
    AgentExecutionCreateInput,
    AgentUpdateInput,
    ApiKeyCreateInput,
    ArtifactCreateInput,
    ArtifactUpdateInput,
    BudgetUpdateInput,
    CompleteSetupInput,
    ContinueRunInput,
    DemoChatMessageInput,
    EvaluationResultInput,
    EvaluationRunCreateInput,
    EvaluationSuiteCreateInput,
    EvaluationTestCaseInput,
    FetchModelsInput,
    InviteCreateInput,
    McpServerCreateInput,
    McpServerUpdateInput,
    MemoryEntryCreateInput,
    OrchestratorCreateInput,
    OrchestratorUpdateInput,
    PromptCreateInput,
    PromptUpdateInput,
    PromptVersionCreateInput,
    ProviderConfigInput,
    ScheduleCreateInput,
    ScheduleUpdateInput,
    SecretCreateInput,
    SecretUpdateInput,
    StorageSettingsInput,
    TeamCreateInput,
    TeamUpdateInput,
    TelemetryEventCreateInput,
    ToolCreateInput,
    ToolUpdateInput,
    UserUpdateInput,
    WebhookSubscriptionCreateInput,
    WebhookTestInput,
    WorkflowCreateInput,
    WorkflowUpdateInput,
    WorkspaceCreateInput,
    WorkspaceUpdateInput,
)
from app.graphql.mutations.memory import (
    ClearSessionMemoryPayload,
    ConsolidateMemoryPayload,
    DeleteMemoryEntryPayload,
)
from app.graphql.mutations.mcp import (
    DeleteMcpMarketplaceEntryPayload,
    InvokeMcpToolPayload,
    DeleteMcpServerPayload,
    SeedMcpModelsPayload,
)
from app.graphql.mutations.orchestrators import DeleteOrchestratorPayload
from app.graphql.mutations.prompts import DeletePromptPayload
from app.graphql.mutations.providers import (
    DeleteProviderConfigPayload,
    DeleteWorkspaceProviderOverridePayload,
)
from app.graphql.mutations.runs import ContinueRunPayload, RunInvocationPayload
from app.graphql.mutations.schedules import (
    DeleteRunSchedulePayload,
    RunScheduleNowPayload,
)
from app.graphql.mutations.secrets import (
    CreateApiKeyPayload,
    DeleteApiKeyPayload,
    DeleteSecretPayload,
)
from app.graphql.mutations.team import CancelInvitePayload, CreateInvitePayload
from app.graphql.mutations.teams import DeleteTeamPayload
from app.graphql.mutations.tools import DeleteToolPayload
from app.graphql.mutations.users import DeleteUserPayload
from app.graphql.mutations.webhooks import (
    CreateWebhookSubscriptionPayload,
    DeleteWebhookSubscriptionPayload,
    RotateWebhookSecretPayload,
)
from app.graphql.mutations.workflows import (
    CreateWorkflowWebhookTokenPayload,
    DeleteWorkflowPayload,
)
from app.graphql.mutations.workspaces import DeleteWorkspacePayload
from app.graphql.queries import (
    resolve_ab_test,
    resolve_ab_test_results,
    resolve_ab_test_variants,
    resolve_ab_tests,
    resolve_admin_settings,
    resolve_agent,
    resolve_agent_run,
    resolve_agent_runs,
    resolve_agents,
    resolve_api_keys,
    resolve_artifact,
    resolve_artifacts,
    resolve_audit_logs,
    resolve_budget,
    resolve_cost_breakdown,
    resolve_cost_summary,
    resolve_dashboard_stats,
    resolve_demo_workspace,
    resolve_detect_provider,
    resolve_evaluation_regression,
    resolve_evaluation_run,
    resolve_evaluation_runs,
    resolve_evaluation_suite,
    resolve_evaluation_suites,
    resolve_execution_trace,
    resolve_gallery_agent,
    resolve_gallery_agents,
    resolve_instance_mcp_servers,
    resolve_invites,
    resolve_mcp_calls,
    resolve_mcp_costs,
    resolve_mcp_gateway_tools,
    resolve_mcp_marketplace,
    resolve_mcp_models,
    resolve_mcp_server,
    resolve_mcp_servers,
    resolve_mcp_tools,
    resolve_member_role,
    resolve_memory_entries,
    resolve_memory_entry,
    resolve_memory_session,
    resolve_memory_sessions,
    resolve_my_invites,
    resolve_orchestrator,
    resolve_orchestrator_run,
    resolve_orchestrator_runs,
    resolve_orchestrators,
    resolve_prompt,
    resolve_prompt_version,
    resolve_prompt_versions,
    resolve_prompts,
    resolve_provider,
    resolve_providers,
    resolve_public_prompts,
    resolve_public_tools,
    resolve_render_prompt,
    resolve_run_schedule,
    resolve_run_schedules,
    resolve_search_memory,
    resolve_secret,
    resolve_secrets,
    resolve_setup_status,
    resolve_sso_config,
    resolve_storage_settings,
    resolve_team,
    resolve_team_activity,
    resolve_team_activity_stats,
    resolve_team_run,
    resolve_run,
    resolve_runs,
    resolve_team_runs,
    resolve_teams,
    resolve_telemetry_events,
    resolve_telemetry_stats,
    resolve_tool,
    resolve_tool_executions,
    resolve_tools,
    resolve_two_factor_status,
    resolve_user,
    resolve_user_lookup,
    resolve_users,
    resolve_webhook_deliveries,
    resolve_webhook_log,
    resolve_webhook_logs,
    resolve_webhook_subscription,
    resolve_webhook_subscriptions,
    resolve_workflow,
    resolve_workflow_execution,
    resolve_workflow_executions,
    resolve_workflows,
    resolve_workspace,
    resolve_workspace_provider_overrides,
    resolve_workspace_stats,
    resolve_workspaces,
)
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
from app.graphql.types.agent import Agent, AgentExecution
from app.graphql.types.artifact import Artifact, ArtifactConnection
from app.graphql.types.catalog import (
    DetectedProvider,
    McpCallConnection,
    McpCostDashboard,
    McpMarketplaceItemConnection,
    McpServer,
    McpServerConnection,
    McpServerRefreshResult,
    McpServerTestResult,
    McpToolInfoConnection,
    ModelInfoConnection,
    ProviderConfig,
    ProviderConfigConnection,
    ProviderModels,
    ProviderTestResult,
    WorkspaceProviderOverride,
    WorkspaceProviderOverrideConnection,
    GalleryAgent,
    GalleryAgentConnection,
)
from app.graphql.types.dashboard import DashboardStats, WorkspaceStats
from app.graphql.types.memory import (
    MemoryEntry,
    MemoryEntryConnection,
    MemorySession,
    MemorySessionConnection,
)
from app.graphql.types.ops import (
    AbTest,
    AbTestConnection,
    AbTestResult,
    AbTestResults,
    AbTestVariant,
    AbTestVariantConnection,
    ApiKeyConnection,
    Budget,
    CostBreakdown,
    EvaluationRegression,
    EvaluationResult,
    EvaluationRun,
    EvaluationRunConnection,
    EvaluationSuite,
    EvaluationSuiteConnection,
    EvaluationTestCase,
    Invite,
    InviteConnection,
    MemberRole,
    PeriodCosts,
    RunSchedule,
    RunScheduleConnection,
    Secret,
    SecretConnection,
    TeamActivityEntryConnection,
    TeamActivityStats,
    WebhookDelivery,
    WebhookDeliveryConnection,
    WebhookLog,
    WebhookLogConnection,
    WebhookSubscription,
    WebhookSubscriptionConnection,
)
from app.graphql.types.orchestrator import (
    Orchestrator,
    OrchestratorConnection,
    Team,
    TeamConnection,
)
from app.graphql.types.prompt import (
    Prompt,
    PromptConnection,
    PromptVersion,
    PromptVersionConnection,
    RenderedPrompt,
)
from app.graphql.types.run import ExecutionTrace, Run, RunConnection
from app.graphql.types.telemetry import (
    AuditAction,
    AuditLogConnection,
    EventSeverity,
    TelemetryEvent,
    TelemetryEventConnection,
    TelemetryStats,
)
from app.graphql.types.tool import (
    McpToolConnection,
    Tool,
    ToolConnection,
    ToolExecuteResult,
    ToolExecutionConnection,
)
from app.graphql.types.workflow import (
    Workflow,
    WorkflowConnection,
    WorkflowExecution,
    WorkflowExecutionConnection,
)
from app.graphql.types.workspace import AgentConnection, Workspace, WorkspaceConnection


@strawberry.type
class Query:
    @strawberry.field
    def ping(self) -> str:
        return "pong"

    @strawberry.field
    def viewer(self, info: Info[GraphQLContext, None]) -> User:
        """The current user: signed-in user, local user, or guest.

        The context user is never None, so this always resolves.
        Guests get the synthetic guest user (id ``guest``).
        """
        return User.from_dict(info.context.user)

    @strawberry.field
    async def workspaces(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> WorkspaceConnection:
        """Own workspaces only. REST twin: GET /api/v1/workspaces."""
        return await resolve_workspaces(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def workspace(
        self, info: Info[GraphQLContext, None], id: strawberry.ID
    ) -> Workspace:
        """One workspace. REST twin: GET /api/v1/workspaces/{id}."""
        return await resolve_workspace(info, str(id))

    @strawberry.field
    async def agents(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> AgentConnection:
        """Agents in a workspace. REST twin: GET /workspaces/{id}/agents."""
        return await resolve_agents(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def agent(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Agent:
        """One agent. REST twin: GET /workspaces/{id}/agents/{aid}."""
        return await resolve_agent(info, str(workspace_id), str(id))

    @strawberry.field
    async def dashboard_stats(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID | None = None,
        days: int = 30,
    ) -> DashboardStats:
        """Aggregate dashboard numbers. REST twin: GET /api/v1/dashboard/stats."""
        return await resolve_dashboard_stats(
            info,
            str(workspace_id) if workspace_id else None,
            days=days,
        )

    @strawberry.field
    async def workspace_stats(
        self, info: Info[GraphQLContext, None], workspace_id: strawberry.ID
    ) -> WorkspaceStats:
        """Resource counts for one workspace. REST twin: GET /workspaces/{id}/stats."""
        return await resolve_workspace_stats(info, str(workspace_id))

    @strawberry.field
    async def agent_runs(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        agent_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> RunConnection:
        """Runs for an agent. REST twin: GET /workspaces/{id}/agents/{aid}/runs."""
        return await resolve_agent_runs(
            info,
            str(workspace_id),
            str(agent_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def agent_run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        agent_id: strawberry.ID,
        run_id: strawberry.ID,
    ) -> Run:
        """One agent run, with trace steps. REST twin: GET .../runs/{rid}."""
        return await resolve_agent_run(
            info, str(workspace_id), str(agent_id), str(run_id)
        )

    @strawberry.field
    async def orchestrator_runs(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        orchestrator_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> RunConnection:
        """Parent runs for an orchestrator. REST twin: GET .../orchestrators/{oid}/runs."""
        return await resolve_orchestrator_runs(
            info,
            str(workspace_id),
            str(orchestrator_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def orchestrator_run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        orchestrator_id: strawberry.ID,
        run_id: strawberry.ID,
    ) -> Run:
        """One orchestrator parent run. REST twin: GET .../runs/{rid}."""
        return await resolve_orchestrator_run(
            info, str(workspace_id), str(orchestrator_id), str(run_id)
        )

    @strawberry.field
    async def team_runs(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        team_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> RunConnection:
        """Parent runs for a team. REST twin: GET .../teams/{tid}/runs."""
        return await resolve_team_runs(
            info,
            str(workspace_id),
            str(team_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def team_run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        team_id: strawberry.ID,
        run_id: strawberry.ID,
    ) -> Run:
        """One team parent run. REST twin: GET .../runs/{rid}."""
        return await resolve_team_run(
            info, str(workspace_id), str(team_id), str(run_id)
        )

    @strawberry.field
    async def runs(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        status: str | None = None,
        parent_only: bool = True,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> RunConnection:
        """Every run in a workspace, newest first, for external clients."""
        return await resolve_runs(
            info,
            str(workspace_id),
            status=status,
            parent_only=parent_only,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Run:
        """One run by id. Poll this after a background run start."""
        return await resolve_run(info, str(workspace_id), str(id))

    @strawberry.field
    async def telemetry_events(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        event_type: str | None = None,
        severity: EventSeverity | None = None,
        execution_id: strawberry.ID | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> TelemetryEventConnection:
        """Telemetry events. REST twin: GET /workspaces/{id}/events."""
        return await resolve_telemetry_events(
            info,
            str(workspace_id),
            event_type=event_type,
            severity=severity,
            execution_id=str(execution_id) if execution_id else None,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def telemetry_stats(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        days: int = 7,
    ) -> TelemetryStats:
        """Workspace telemetry totals. REST twin: GET .../events/stats."""
        return await resolve_telemetry_stats(info, str(workspace_id), days=days)

    @strawberry.field
    async def audit_logs(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        action: AuditAction | None = None,
        resource_type: str | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> AuditLogConnection:
        """Audit logs. REST twin: GET /workspaces/{id}/audit-logs."""
        return await resolve_audit_logs(
            info,
            str(workspace_id),
            action=action,
            resource_type=resource_type,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def execution_trace(
        self, info: Info[GraphQLContext, None], execution_id: strawberry.ID
    ) -> ExecutionTrace:
        """One trace for a run or a workflow execution.

        REST twin: GET .../executions/{eid}/trace.
        """
        return await resolve_execution_trace(info, str(execution_id))

    # ─── PR 6: orchestrators and teams ────────────────────

    @strawberry.field
    async def orchestrators(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> OrchestratorConnection:
        """Orchestrators in a workspace. REST twin: GET .../orchestrators."""
        return await resolve_orchestrators(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def orchestrator(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Orchestrator:
        """One orchestrator. REST twin: GET .../orchestrators/{oid}."""
        return await resolve_orchestrator(info, str(workspace_id), str(id))

    @strawberry.field
    async def teams(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> TeamConnection:
        """Teams in a workspace. REST twin: GET .../teams."""
        return await resolve_teams(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def team(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Team:
        """One team. REST twin: GET .../teams/{tid}."""
        return await resolve_team(info, str(workspace_id), str(id))

    # ─── PR 6: prompts ────────────────────────────────────

    @strawberry.field
    async def prompts(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> PromptConnection:
        """Prompts in a workspace. REST twin: GET /workspaces/{id}/prompts."""
        return await resolve_prompts(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def prompt(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Prompt:
        """One prompt. REST twin: GET /prompts/{id}."""
        return await resolve_prompt(info, str(workspace_id), str(id))

    @strawberry.field
    async def public_prompts(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> PromptConnection:
        """Public prompts. REST twin: GET /prompts/public."""
        return await resolve_public_prompts(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def prompt_versions(
        self,
        info: Info[GraphQLContext, None],
        prompt_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> PromptVersionConnection:
        """Versions of a prompt. REST twin: GET /prompts/{id}/versions."""
        return await resolve_prompt_versions(
            info,
            str(prompt_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def prompt_version(
        self,
        info: Info[GraphQLContext, None],
        prompt_id: strawberry.ID,
        version: int,
    ) -> PromptVersion:
        """One version of a prompt. REST twin: GET /prompts/{id}/versions/{v}."""
        return await resolve_prompt_version(info, str(prompt_id), version)

    @strawberry.field
    async def render_prompt(
        self,
        info: Info[GraphQLContext, None],
        prompt_id: strawberry.ID,
        variables: JSON | None = None,
        version: int | None = None,
    ) -> RenderedPrompt:
        """Render a prompt template with variables.

        REST twin: POST /prompts/{id}/render. A query, not a
        mutation: rendering is pure compute, no write.
        """
        return await resolve_render_prompt(
            info, str(prompt_id), variables=variables, version=version
        )

    # ─── PR 6: tools ──────────────────────────────────────

    @strawberry.field
    async def tools(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
        include_inactive: bool | None = None,
    ) -> ToolConnection:
        """Tools in a workspace. REST twin: GET /workspaces/{id}/tools."""
        return await resolve_tools(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
            include_inactive=include_inactive,
        )

    @strawberry.field
    async def tool(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Tool:
        """One tool. REST twin: GET /tools/{id}."""
        return await resolve_tool(info, str(workspace_id), str(id))

    @strawberry.field
    async def tool_executions(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        tool_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> ToolExecutionConnection:
        """Executions for a tool. REST twin: GET /tools/{id}/executions."""
        return await resolve_tool_executions(
            info,
            str(workspace_id),
            str(tool_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def public_tools(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> ToolConnection:
        """Public tools. REST twin: GET /tools/public."""
        return await resolve_public_tools(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def mcp_tools(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> McpToolConnection:
        """Tools from the workspace's enabled MCP servers. REST twin: GET .../mcp-tools."""
        return await resolve_mcp_tools(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    # ─── PR 6: memory ─────────────────────────────────────

    @strawberry.field
    async def memory_entries(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        agent_id: strawberry.ID | None = None,
        memory_type: str | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> MemoryEntryConnection:
        """Memory entries in a workspace. REST twin: GET .../memory."""
        return await resolve_memory_entries(
            info,
            str(workspace_id),
            agent_id=str(agent_id) if agent_id else None,
            memory_type=memory_type,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def memory_sessions(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> MemorySessionConnection:
        """Session summaries for a workspace. REST twin: GET .../memory/sessions."""
        return await resolve_memory_sessions(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def memory_session(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        session_id: str,
    ) -> MemorySession:
        """One session, summarised. REST twin: GET .../memory/sessions/{sid}."""
        return await resolve_memory_session(info, str(workspace_id), session_id)

    @strawberry.field
    async def search_memory(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        query: str,
        agent_id: strawberry.ID | None = None,
        memory_type: str | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> MemoryEntryConnection:
        """Search memory entries by keyword. REST twin: GET .../memory/search."""
        return await resolve_search_memory(
            info,
            str(workspace_id),
            query,
            agent_id=str(agent_id) if agent_id else None,
            memory_type=memory_type,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def memory_entry(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        entry_id: strawberry.ID,
    ) -> MemoryEntry:
        """One memory entry. REST twin: GET /memory/{entry_id}."""
        return await resolve_memory_entry(info, str(workspace_id), str(entry_id))

    # ─── PR 6: workflows ──────────────────────────────────

    @strawberry.field
    async def workflows(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> WorkflowConnection:
        """Workflows in a workspace. REST twin: GET .../workflows."""
        return await resolve_workflows(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def workflow(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Workflow:
        """One workflow. REST twin: GET .../workflows/{id}."""
        return await resolve_workflow(info, str(workspace_id), str(id))

    @strawberry.field
    async def workflow_executions(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        workflow_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
        is_test: bool | None = None,
    ) -> WorkflowExecutionConnection:
        """Executions of a workflow. REST twin: GET .../workflows/{id}/executions."""
        return await resolve_workflow_executions(
            info,
            str(workspace_id),
            str(workflow_id),
            first=first,
            after=after,
            last=last,
            before=before,
            is_test=is_test,
        )

    @strawberry.field
    async def workflow_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        workflow_id: strawberry.ID,
        execution_id: strawberry.ID,
    ) -> WorkflowExecution:
        """One workflow execution. REST twin: GET .../executions/{eid}."""
        return await resolve_workflow_execution(
            info, str(workspace_id), str(workflow_id), str(execution_id)
        )

    # ─── PR 6: artifacts ──────────────────────────────────

    @strawberry.field
    async def artifacts(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        content_type: str | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> ArtifactConnection:
        """Artifacts in a workspace, metadata only. REST twin: GET .../artifacts."""
        return await resolve_artifacts(
            info,
            str(workspace_id),
            content_type=content_type,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def artifact(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Artifact:
        """One artifact, metadata only. REST twin: GET .../artifacts/{id}."""
        return await resolve_artifact(info, str(workspace_id), str(id))

    # ─── PR 6: gallery ────────────────────────────────────

    @strawberry.field
    async def gallery_agents(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> GalleryAgentConnection:
        """Published agents, newest first. REST twin: GET /gallery (public)."""
        return await resolve_gallery_agents(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def gallery_agent(
        self, info: Info[GraphQLContext, None], id: strawberry.ID
    ) -> GalleryAgent:
        """One published agent. REST twin: GET /gallery/{id} (public)."""
        return await resolve_gallery_agent(info, str(id))

    # ─── PR 6: providers ──────────────────────────────────

    @strawberry.field
    async def providers(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> ProviderConfigConnection:
        """Configured LLM providers. REST twin: GET /mcp/providers."""
        return await resolve_providers(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def provider(
        self, info: Info[GraphQLContext, None], name: str
    ) -> ProviderConfig:
        """One provider config. REST twin: GET /mcp/providers/{provider}."""
        return await resolve_provider(info, name)

    @strawberry.field
    async def detect_provider(
        self, info: Info[GraphQLContext, None], key_prefix: str
    ) -> DetectedProvider:
        """Detect the provider from a key prefix. REST twin: GET /mcp/providers/detect."""
        return await resolve_detect_provider(info, key_prefix)

    @strawberry.field
    async def workspace_provider_overrides(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> WorkspaceProviderOverrideConnection:
        """Provider overrides for a workspace. REST twin: GET .../providers."""
        return await resolve_workspace_provider_overrides(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    # ─── PR 6: MCP gateway and custom servers ─────────────

    @strawberry.field
    async def mcp_servers(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> McpServerConnection:
        """Custom MCP servers for a workspace. REST twin: GET .../mcp-servers."""
        return await resolve_mcp_servers(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def instance_mcp_servers(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> McpServerConnection:
        """Instance-level MCP servers. REST twin: GET /mcp/servers (superuser)."""
        return await resolve_instance_mcp_servers(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def mcp_server(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> McpServerConnection:
        """One workspace MCP server. REST twin: GET .../mcp-servers/{id}."""
        return await resolve_mcp_server(info, str(workspace_id), str(id))

    @strawberry.field
    async def mcp_marketplace(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> McpMarketplaceItemConnection:
        """Curated MCP servers. REST twin: GET /mcp/marketplace (public)."""
        return await resolve_mcp_marketplace(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def mcp_gateway_tools(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> McpToolInfoConnection:
        """Tools the AgentOS MCP server exposes, read live. REST twin: GET /mcp/tools (public)."""
        return await resolve_mcp_gateway_tools(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def mcp_models(
        self,
        info: Info[GraphQLContext, None],
        provider: str | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> ModelInfoConnection:
        """Available LLM models with pricing. REST twin: GET /mcp/models (public)."""
        return await resolve_mcp_models(
            info,
            provider=provider,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def mcp_costs(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID | None = None,
        days: int = 30,
    ) -> McpCostDashboard:
        """LLM cost dashboard, scoped to the caller's workspaces. REST twin: GET /mcp/costs."""
        return await resolve_mcp_costs(
            info,
            workspace_id=str(workspace_id) if workspace_id else None,
            days=days,
        )

    @strawberry.field
    async def mcp_calls(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID | None = None,
        execution_id: strawberry.ID | None = None,
        limit: int = 50,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> McpCallConnection:
        """Recent LLM calls, scoped to the caller's workspaces. REST twin: GET /mcp/calls."""
        return await resolve_mcp_calls(
            info,
            workspace_id=str(workspace_id) if workspace_id else None,
            execution_id=str(execution_id) if execution_id else None,
            limit=limit,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    # ─── PR 6: budgets ────────────────────────────────────

    @strawberry.field
    async def budget(
        self, info: Info[GraphQLContext, None], workspace_id: strawberry.ID
    ) -> Budget:
        """Budget settings and current usage. REST twin: GET .../budget."""
        return await resolve_budget(info, str(workspace_id))

    @strawberry.field
    async def cost_summary(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        period: str = "monthly",
    ) -> PeriodCosts:
        """Cost totals for a period. REST twin: GET .../budget/costs."""
        return await resolve_cost_summary(info, str(workspace_id), period=period)

    @strawberry.field
    async def cost_breakdown(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        period: str = "monthly",
    ) -> CostBreakdown:
        """Cost split by agent and user. REST twin: GET .../budget/costs/breakdown."""
        return await resolve_cost_breakdown(info, str(workspace_id), period=period)

    # ─── PR 6: evaluations ────────────────────────────────

    @strawberry.field
    async def evaluation_suites(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> EvaluationSuiteConnection:
        """Evaluation suites. REST twin: GET .../evaluations/suites."""
        return await resolve_evaluation_suites(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def evaluation_suite(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> EvaluationSuite:
        """One evaluation suite. REST twin: GET .../evaluations/suites/{id}."""
        return await resolve_evaluation_suite(info, str(workspace_id), str(id))

    @strawberry.field
    async def evaluation_runs(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        suite_id: strawberry.ID | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> EvaluationRunConnection:
        """Evaluation runs. REST twin: GET .../evaluations/runs."""
        return await resolve_evaluation_runs(
            info,
            str(workspace_id),
            suite_id=str(suite_id) if suite_id else None,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def evaluation_run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> EvaluationRun:
        """One evaluation run. REST twin: GET .../evaluations/runs/{id}."""
        return await resolve_evaluation_run(info, str(workspace_id), str(id))

    @strawberry.field
    async def evaluation_regression(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        run_id: strawberry.ID,
        threshold: float = 0.1,
    ) -> EvaluationRegression:
        """Regression check for one run. REST twin: GET .../runs/{id}/regression."""
        return await resolve_evaluation_regression(
            info, str(workspace_id), str(run_id), threshold=threshold
        )

    # ─── PR 6: A/B tests ──────────────────────────────────

    @strawberry.field
    async def ab_tests(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> AbTestConnection:
        """A/B tests. REST twin: GET .../ab-tests."""
        return await resolve_ab_tests(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def ab_test(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> AbTest:
        """One A/B test. REST twin: GET .../ab-tests/{id}."""
        return await resolve_ab_test(info, str(workspace_id), str(id))

    @strawberry.field
    async def ab_test_results(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        test_id: strawberry.ID,
    ) -> AbTestResults:
        """Aggregated results for a test. REST twin: GET .../ab-tests/{id}/results."""
        return await resolve_ab_test_results(info, str(workspace_id), str(test_id))

    @strawberry.field
    async def ab_test_variants(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        test_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> AbTestVariantConnection:
        """Variants of a test. REST twin: GET .../ab-tests/{id}/variants."""
        return await resolve_ab_test_variants(
            info,
            str(workspace_id),
            str(test_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    # ─── PR 6: secrets and API keys ───────────────────────

    @strawberry.field
    async def secrets(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> SecretConnection:
        """Secrets in a workspace, metadata only. REST twin: GET .../secrets."""
        return await resolve_secrets(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def secret(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Secret:
        """One secret, metadata only. REST twin: GET .../secrets/{id}."""
        return await resolve_secret(info, str(workspace_id), str(id))

    @strawberry.field
    async def api_keys(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> ApiKeyConnection:
        """The caller's API keys, metadata only. REST twin: GET /api-keys."""
        return await resolve_api_keys(
            info, first=first, after=after, last=last, before=before
        )

    # ─── PR 6: invites and members ────────────────────────

    @strawberry.field
    async def invites(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> InviteConnection:
        """Pending invitations for a workspace. REST twin: GET .../team/invites."""
        return await resolve_invites(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def my_invites(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> InviteConnection:
        """Pending invites addressed to the signed-in user. REST twin: GET /invites/mine."""
        return await resolve_my_invites(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def member_role(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        user_id: strawberry.ID,
    ) -> MemberRole:
        """One member's role and permissions. REST twin: GET .../team/members/{uid}/role."""
        return await resolve_member_role(info, str(workspace_id), str(user_id))

    @strawberry.field
    async def team_activity(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> TeamActivityEntryConnection:
        """Recent activity for a workspace. REST twin: GET .../team/activity."""
        return await resolve_team_activity(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def team_activity_stats(
        self, info: Info[GraphQLContext, None], workspace_id: strawberry.ID
    ) -> TeamActivityStats:
        """Activity statistics. REST twin: GET .../team/activity/stats."""
        return await resolve_team_activity_stats(info, str(workspace_id))

    # ─── PR 6: schedules ──────────────────────────────────

    @strawberry.field
    async def run_schedules(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        target_type: str | None = None,
        target_id: strawberry.ID | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> RunScheduleConnection:
        """Schedules in a workspace. REST twin: GET .../schedules."""
        return await resolve_run_schedules(
            info,
            str(workspace_id),
            target_type=target_type,
            target_id=str(target_id) if target_id else None,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def run_schedule(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> RunSchedule:
        """One schedule. REST twin: GET .../schedules/{id}."""
        return await resolve_run_schedule(info, str(workspace_id), str(id))

    # ─── PR 6: webhooks ───────────────────────────────────

    @strawberry.field
    async def webhook_subscriptions(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> WebhookSubscriptionConnection:
        """Webhook subscriptions. REST twin: GET .../webhook-subscriptions."""
        return await resolve_webhook_subscriptions(
            info,
            str(workspace_id),
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def webhook_subscription(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> WebhookSubscription:
        """One subscription. REST twin: GET .../webhook-subscriptions/{id}."""
        return await resolve_webhook_subscription(info, str(workspace_id), str(id))

    @strawberry.field
    async def webhook_deliveries(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        subscription_id: strawberry.ID | None = None,
        status: str | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> WebhookDeliveryConnection:
        """Delivery log for a workspace. REST twin: GET .../webhook-subscriptions/deliveries/list."""
        return await resolve_webhook_deliveries(
            info,
            str(workspace_id),
            subscription_id=str(subscription_id) if subscription_id else None,
            status=status,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def webhook_logs(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        webhook_id: str | None = None,
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> WebhookLogConnection:
        """Webhook debugger logs. REST twin: GET .../webhook-debugger/logs."""
        return await resolve_webhook_logs(
            info,
            str(workspace_id),
            webhook_id=webhook_id,
            first=first,
            after=after,
            last=last,
            before=before,
        )

    @strawberry.field
    async def webhook_log(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> WebhookLog:
        """One webhook log entry. REST twin: GET .../webhook-debugger/logs/{id}."""
        return await resolve_webhook_log(info, str(workspace_id), str(id))

    # ─── PR 6: settings, demo, auth reads ─────────────────

    @strawberry.field
    async def setup_status(self, info: Info[GraphQLContext, None]) -> SetupStatus:
        """First-run setup state. REST twin: GET /admin/setup/status (public)."""
        return await resolve_setup_status(info)

    @strawberry.field
    async def admin_settings(
        self, info: Info[GraphQLContext, None]
    ) -> AdminSettings:
        """Every deployment setting. REST twin: GET /admin/settings (superuser)."""
        return await resolve_admin_settings(info)

    @strawberry.field
    async def storage_settings(
        self, info: Info[GraphQLContext, None]
    ) -> StorageSettings:
        """Object storage config. REST twin: GET /admin/settings/storage (superuser)."""
        return await resolve_storage_settings(info)

    @strawberry.field
    async def demo_workspace(
        self, info: Info[GraphQLContext, None]
    ) -> DemoWorkspace:
        """The public demo workspace. REST twin: GET /demo/workspace (guest-readable)."""
        return await resolve_demo_workspace(info)

    @strawberry.field
    async def sso_config(self, info: Info[GraphQLContext, None]) -> SsoConfig:
        """SSO posture. REST twin: GET /auth/sso/config (public)."""
        return await resolve_sso_config(info)

    @strawberry.field
    async def two_factor_status(
        self, info: Info[GraphQLContext, None]
    ) -> TwoFactorStatus:
        """2FA status for the signed-in user. REST twin: GET /auth/2fa/status."""
        return await resolve_two_factor_status(info)

    @strawberry.field
    async def users(
        self,
        info: Info[GraphQLContext, None],
        first: int | None = None,
        after: str | None = None,
        last: int | None = None,
        before: str | None = None,
    ) -> UserConnection:
        """All users, newest first. REST twin: GET /users (superuser)."""
        return await resolve_users(
            info, first=first, after=after, last=last, before=before
        )

    @strawberry.field
    async def user(
        self, info: Info[GraphQLContext, None], id: strawberry.ID
    ) -> User:
        """One user: self or superuser. REST twin: GET /users/{id}."""
        return await resolve_user(info, str(id))

    @strawberry.field
    async def user_lookup(
        self, info: Info[GraphQLContext, None], email: str
    ) -> User:
        """Look up a user by email. REST twin: GET /users/lookup."""
        return await resolve_user_lookup(info, email)


@strawberry.type
class Mutation:
    """PR 7: first mutations. PR 8: every remaining mutation.

    Every mutation mirrors its REST write one for one: same service
    function, same workspace check, same minimum role from
    ARCHITECTURE.md section 5. Mutations run serially in document
    order, so a mutation that creates an agent and then binds it to
    a prompt can be two fields in one document. Deletes return a
    payload with the object plus a success flag, because REST
    answers 204 there.
    """

    # ─── Workspaces ───────────────────────────────────────

    @strawberry.field
    async def create_workspace(
        self, info: Info[GraphQLContext, None], input: WorkspaceCreateInput
    ) -> Workspace:
        """Create a workspace. REST twin: POST /api/v1/workspaces."""
        return await resolve_create_workspace(info, input)

    @strawberry.field
    async def update_workspace(
        self,
        info: Info[GraphQLContext, None],
        id: strawberry.ID,
        input: WorkspaceUpdateInput,
    ) -> Workspace:
        """Update a workspace. REST twin: PATCH /workspaces/{id} (Admin+)."""
        return await resolve_update_workspace(info, str(id), input)

    @strawberry.field
    async def delete_workspace(
        self, info: Info[GraphQLContext, None], id: strawberry.ID
    ) -> DeleteWorkspacePayload:
        """Delete a workspace. REST twin: DELETE /workspaces/{id} (Owner)."""
        return await resolve_delete_workspace(info, str(id))

    # ─── Agents ───────────────────────────────────────────

    @strawberry.field
    async def create_agent(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: AgentCreateInput,
    ) -> Agent:
        """Create an agent. REST twin: POST /workspaces/{id}/agents."""
        return await resolve_create_agent(info, str(workspace_id), input)

    @strawberry.field
    async def update_agent(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: AgentUpdateInput,
    ) -> Agent:
        """Update an agent. REST twin: PATCH .../agents/{aid}."""
        return await resolve_update_agent(info, str(workspace_id), str(id), input)

    @strawberry.field
    async def delete_agent(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteAgentPayload:
        """Delete an agent. REST twin: DELETE .../agents/{aid}."""
        return await resolve_delete_agent(info, str(workspace_id), str(id))

    @strawberry.field
    async def publish_agent(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Agent:
        """Publish an agent to the gallery. REST twin: POST .../agents/{aid}/publish."""
        return await resolve_publish_agent(info, str(workspace_id), str(id))

    @strawberry.field
    async def unpublish_agent(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Agent:
        """Remove an agent from the gallery. REST twin: DELETE .../agents/{aid}/publish."""
        return await resolve_unpublish_agent(info, str(workspace_id), str(id))

    # ─── Prompts ──────────────────────────────────────────

    @strawberry.field
    async def create_prompt(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: PromptCreateInput,
    ) -> Prompt:
        """Create a prompt. REST twin: POST /workspaces/{id}/prompts."""
        return await resolve_create_prompt(info, str(workspace_id), input)

    @strawberry.field
    async def update_prompt(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: PromptUpdateInput,
    ) -> Prompt:
        """Update a prompt. REST twin: PATCH /prompts/{id}."""
        return await resolve_update_prompt(info, str(workspace_id), str(id), input)

    @strawberry.field
    async def delete_prompt(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeletePromptPayload:
        """Delete a prompt. REST twin: DELETE /prompts/{id}."""
        return await resolve_delete_prompt(info, str(workspace_id), str(id))

    @strawberry.field
    async def create_prompt_version(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        prompt_id: strawberry.ID,
        input: PromptVersionCreateInput,
    ) -> PromptVersion:
        """Add a version to a prompt. REST twin: POST /prompts/{id}/versions."""
        return await resolve_create_prompt_version(
            info, str(workspace_id), str(prompt_id), input
        )

    @strawberry.field
    async def rollback_prompt_version(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        prompt_id: strawberry.ID,
        version: int,
    ) -> PromptVersion:
        """Roll back to an older version. REST twin: POST /prompts/{id}/rollback/{v}."""
        return await resolve_rollback_prompt_version(
            info, str(workspace_id), str(prompt_id), version
        )

    # ─── Tools ────────────────────────────────────────────

    @strawberry.field
    async def create_tool(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: ToolCreateInput,
    ) -> Tool:
        """Create a tool. REST twin: POST /workspaces/{id}/tools (Admin+)."""
        return await resolve_create_tool(info, str(workspace_id), input)

    @strawberry.field
    async def update_tool(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: ToolUpdateInput,
    ) -> Tool:
        """Update a tool. REST twin: PATCH /tools/{id} (Admin+)."""
        return await resolve_update_tool(info, str(workspace_id), str(id), input)

    @strawberry.field
    async def delete_tool(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteToolPayload:
        """Delete a tool. REST twin: DELETE /tools/{id}."""
        return await resolve_delete_tool(info, str(workspace_id), str(id))

    @strawberry.field
    async def execute_tool(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        args: JSON | None = None,
    ) -> ToolExecuteResult:
        """Execute one tool directly. REST twin: POST .../tools/{id}/execute."""
        return await resolve_execute_tool(
            info, str(workspace_id), str(id), args=args
        )

    # ─── Secrets and API keys ─────────────────────────────

    @strawberry.field
    async def create_secret(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: SecretCreateInput,
    ) -> Secret:
        """Create a secret. REST twin: POST /workspaces/{id}/secrets (Admin+)."""
        return await resolve_create_secret(info, str(workspace_id), input)

    @strawberry.field
    async def update_secret(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: SecretUpdateInput,
    ) -> Secret:
        """Update a secret. REST twin: PATCH .../secrets/{id} (Admin+)."""
        return await resolve_update_secret(info, str(workspace_id), str(id), input)

    @strawberry.field
    async def delete_secret(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteSecretPayload:
        """Delete a secret. REST twin: DELETE .../secrets/{id} (Admin+)."""
        return await resolve_delete_secret(info, str(workspace_id), str(id))

    @strawberry.field
    async def create_api_key(
        self, info: Info[GraphQLContext, None], input: ApiKeyCreateInput
    ) -> CreateApiKeyPayload:
        """Create an API key. REST twin: POST /api-keys.

        The full key is returned once, in this payload, and never
        again.
        """
        return await resolve_create_api_key(info, input)

    @strawberry.field
    async def delete_api_key(
        self, info: Info[GraphQLContext, None], id: strawberry.ID
    ) -> DeleteApiKeyPayload:
        """Revoke an API key. REST twin: DELETE /api-keys/{id}."""
        return await resolve_delete_api_key(info, str(id))

    # ─── PR 8: orchestrators ──────────────────────────────

    @strawberry.field
    async def create_orchestrator(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: OrchestratorCreateInput,
    ) -> Orchestrator:
        """Create an orchestrator. REST twin: POST /workspaces/{id}/orchestrators."""
        return await resolve_create_orchestrator(info, str(workspace_id), input)

    @strawberry.field
    async def update_orchestrator(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: OrchestratorUpdateInput,
    ) -> Orchestrator:
        """Update an orchestrator. REST twin: PATCH .../orchestrators/{oid}."""
        return await resolve_update_orchestrator(
            info, str(workspace_id), str(id), input
        )

    @strawberry.field
    async def delete_orchestrator(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteOrchestratorPayload:
        """Delete an orchestrator. REST twin: DELETE .../orchestrators/{oid}."""
        return await resolve_delete_orchestrator(info, str(workspace_id), str(id))

    # ─── PR 8: teams ──────────────────────────────────────

    @strawberry.field
    async def create_team(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: TeamCreateInput,
    ) -> Team:
        """Create a team. REST twin: POST /workspaces/{id}/teams."""
        return await resolve_create_team(info, str(workspace_id), input)

    @strawberry.field
    async def update_team(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: TeamUpdateInput,
    ) -> Team:
        """Update a team. REST twin: PATCH .../teams/{tid}."""
        return await resolve_update_team(info, str(workspace_id), str(id), input)

    @strawberry.field
    async def delete_team(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteTeamPayload:
        """Delete a team. REST twin: DELETE .../teams/{tid}."""
        return await resolve_delete_team(info, str(workspace_id), str(id))

    # ─── PR 8: run schedules ──────────────────────────────

    @strawberry.field
    async def create_run_schedule(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: ScheduleCreateInput,
    ) -> RunSchedule:
        """Create a schedule. REST twin: POST /workspaces/{id}/schedules."""
        return await resolve_create_run_schedule(info, str(workspace_id), input)

    @strawberry.field
    async def update_run_schedule(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: ScheduleUpdateInput,
    ) -> RunSchedule:
        """Update a schedule. REST twin: PATCH .../schedules/{id}."""
        return await resolve_update_run_schedule(
            info, str(workspace_id), str(id), input
        )

    @strawberry.field
    async def delete_run_schedule(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteRunSchedulePayload:
        """Delete a schedule. REST twin: DELETE .../schedules/{id}."""
        return await resolve_delete_run_schedule(info, str(workspace_id), str(id))

    @strawberry.field
    async def run_schedule_now(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> RunScheduleNowPayload:
        """Fire a schedule once right now. REST twin: POST .../schedules/{id}/run-now."""
        return await resolve_run_schedule_now(info, str(workspace_id), str(id))

    # ─── PR 8: invites and members ────────────────────────

    @strawberry.field
    async def create_invite(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: InviteCreateInput,
    ) -> CreateInvitePayload:
        """Create a team invitation. REST twin: POST .../team/invites (Admin+)."""
        return await resolve_create_invite(info, str(workspace_id), input)

    @strawberry.field
    async def cancel_invite(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        invite_id: strawberry.ID,
    ) -> CancelInvitePayload:
        """Cancel a pending invitation. REST twin: POST .../invites/{id}/cancel (Admin+)."""
        return await resolve_cancel_invite(info, str(workspace_id), str(invite_id))

    @strawberry.field
    async def accept_invite(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        invite_id: strawberry.ID,
    ) -> MemberRole:
        """Accept a team invitation by id. REST twin: POST .../team/invites/accept."""
        return await resolve_accept_invite(info, str(workspace_id), str(invite_id))

    @strawberry.field
    async def decline_invite(
        self, info: Info[GraphQLContext, None], invite_id: strawberry.ID
    ) -> Invite:
        """Decline an invite by row id. REST twin: POST /invites/by-id/{id}/decline."""
        return await resolve_decline_invite(info, str(invite_id))

    @strawberry.field
    async def update_member_role(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        user_id: strawberry.ID,
        role: str,
    ) -> MemberRole:
        """Update a member's role. REST twin: PATCH .../team/members/{uid}/role (Admin+)."""
        return await resolve_update_member_role(
            info, str(workspace_id), str(user_id), role
        )

    # ─── PR 8: providers ──────────────────────────────────

    @strawberry.field
    async def put_provider_config(
        self,
        info: Info[GraphQLContext, None],
        provider: str,
        input: ProviderConfigInput,
    ) -> ProviderConfig:
        """Create or update an LLM provider config. REST twin: PUT /mcp/providers/{provider}."""
        return await resolve_put_provider_config(info, provider, input)

    @strawberry.field
    async def delete_provider_config(
        self, info: Info[GraphQLContext, None], provider: str
    ) -> DeleteProviderConfigPayload:
        """Delete a provider config. REST twin: DELETE /mcp/providers/{provider}."""
        return await resolve_delete_provider_config(info, provider)

    @strawberry.field
    async def fetch_provider_models(
        self,
        info: Info[GraphQLContext, None],
        provider: str,
        input: FetchModelsInput | None = None,
    ) -> ProviderModels:
        """Fetch the live model list from a provider. REST twin: POST .../fetch-models."""
        return await resolve_fetch_provider_models(info, provider, input)

    @strawberry.field
    async def test_provider(
        self, info: Info[GraphQLContext, None], provider: str
    ) -> ProviderTestResult:
        """Test the connection to a configured provider. REST twin: POST .../test."""
        return await resolve_test_provider(info, provider)

    @strawberry.field
    async def put_workspace_provider_override(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        provider: str,
        input: ProviderConfigInput,
    ) -> WorkspaceProviderOverride:
        """Set or replace a workspace provider override. REST twin: PUT .../providers/{provider} (Admin+)."""
        return await resolve_put_workspace_provider_override(
            info, str(workspace_id), provider, input
        )

    @strawberry.field
    async def delete_workspace_provider_override(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        provider: str,
    ) -> DeleteWorkspaceProviderOverridePayload:
        """Delete a workspace provider override. REST twin: DELETE .../providers/{provider} (Admin+)."""
        return await resolve_delete_workspace_provider_override(
            info, str(workspace_id), provider
        )

    @strawberry.field
    async def fetch_workspace_provider_models(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        provider: str,
        input: FetchModelsInput | None = None,
    ) -> ProviderModels:
        """Fetch the live model list for a workspace override. REST twin: POST .../fetch-models (Admin+)."""
        return await resolve_fetch_workspace_provider_models(
            info, str(workspace_id), provider, input
        )

    @strawberry.field
    async def test_workspace_provider(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        provider: str,
    ) -> ProviderTestResult:
        """Test a workspace override's key. REST twin: POST .../test (Admin+)."""
        return await resolve_test_workspace_provider(
            info, str(workspace_id), provider
        )

    # ─── PR 8: MCP servers ────────────────────────────────

    @strawberry.field
    async def create_mcp_server(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: McpServerCreateInput,
    ) -> McpServer:
        """Add a custom MCP server. REST twin: POST .../mcp-servers (Admin+)."""
        return await resolve_create_mcp_server(info, str(workspace_id), input)

    @strawberry.field
    async def update_mcp_server(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: McpServerUpdateInput,
    ) -> McpServer:
        """Edit a workspace MCP server. REST twin: PATCH .../mcp-servers/{id} (Admin+)."""
        return await resolve_update_mcp_server(
            info, str(workspace_id), str(id), input
        )

    @strawberry.field
    async def delete_mcp_server(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteMcpServerPayload:
        """Delete a workspace MCP server. REST twin: DELETE .../mcp-servers/{id} (Admin+)."""
        return await resolve_delete_mcp_server(info, str(workspace_id), str(id))

    @strawberry.field
    async def verify_mcp_server(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: McpServerCreateInput,
    ) -> McpServerTestResult:
        """Verify Connection before saving. REST twin: POST .../mcp-servers/verify (Admin+)."""
        return await resolve_verify_mcp_server(info, str(workspace_id), input)

    @strawberry.field
    async def test_mcp_server(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> McpServerTestResult:
        """Re-run initialize + tools/list on a server. REST twin: POST .../{id}/test (Admin+)."""
        return await resolve_test_mcp_server(info, str(workspace_id), str(id))

    @strawberry.field
    async def refresh_mcp_server(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> McpServerRefreshResult:
        """Re-list a server's tools now and store the diff. REST twin: POST .../{id}/refresh (Admin+)."""
        return await resolve_refresh_mcp_server(info, str(workspace_id), str(id))

    @strawberry.field
    async def enable_mcp_server(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> McpServer:
        """Enable a workspace MCP server. REST twin: POST .../{id}/enable (Admin+)."""
        return await resolve_enable_mcp_server(info, str(workspace_id), str(id))

    @strawberry.field
    async def disable_mcp_server(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> McpServer:
        """Disable a workspace MCP server. REST twin: POST .../{id}/disable (Admin+)."""
        return await resolve_disable_mcp_server(info, str(workspace_id), str(id))

    @strawberry.field
    async def delete_mcp_marketplace_entry(
        self, info: Info[GraphQLContext, None], id: strawberry.ID
    ) -> DeleteMcpMarketplaceEntryPayload:
        """Delete a marketplace entry. REST twin: DELETE /mcp/marketplace/{id} (superuser)."""
        return await resolve_delete_mcp_marketplace_entry(info, str(id))

    @strawberry.field
    async def seed_mcp_models(
        self, info: Info[GraphQLContext, None]
    ) -> SeedMcpModelsPayload:
        """Seed default model pricing into the registry. REST twin: POST /mcp/models/seed."""
        return await resolve_seed_mcp_models(info)

    # ─── PR 8: webhooks ───────────────────────────────────

    @strawberry.field
    async def create_webhook_subscription(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: WebhookSubscriptionCreateInput,
    ) -> CreateWebhookSubscriptionPayload:
        """Subscribe a URL to run events. REST twin: POST .../webhook-subscriptions (Admin+)."""
        return await resolve_create_webhook_subscription(
            info, str(workspace_id), input
        )

    @strawberry.field
    async def delete_webhook_subscription(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteWebhookSubscriptionPayload:
        """Delete a subscription. REST twin: DELETE .../webhook-subscriptions/{id} (Admin+)."""
        return await resolve_delete_webhook_subscription(
            info, str(workspace_id), str(id)
        )

    @strawberry.field
    async def rotate_webhook_secret(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> RotateWebhookSecretPayload:
        """Issue a new signing secret. REST twin: POST .../{id}/rotate (Admin+)."""
        return await resolve_rotate_webhook_secret(
            info, str(workspace_id), str(id)
        )

    @strawberry.field
    async def retry_webhook_delivery(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        delivery_id: strawberry.ID,
    ) -> WebhookDelivery:
        """Retry one failed delivery now. REST twin: POST .../deliveries/{id}/retry (Admin+)."""
        return await resolve_retry_webhook_delivery(
            info, str(workspace_id), str(delivery_id)
        )

    @strawberry.field
    async def retry_failed_webhook_deliveries(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
    ) -> list[WebhookDelivery]:
        """Retry every failed delivery whose backoff elapsed. REST twin: POST .../deliveries/retry-failed (Admin+)."""
        return await resolve_retry_failed_webhook_deliveries(
            info, str(workspace_id)
        )

    @strawberry.field
    async def test_webhook_debugger(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: WebhookTestInput,
    ) -> WebhookLog:
        """Send a test webhook and log the result. REST twin: POST .../webhook-debugger/test."""
        return await resolve_test_webhook_debugger(info, str(workspace_id), input)

    @strawberry.field
    async def retry_webhook_log(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> WebhookLog:
        """Retry a webhook from a previous log entry. REST twin: POST .../webhook-debugger/retry/{id}."""
        return await resolve_retry_webhook_log(info, str(workspace_id), str(id))

    # ─── PR 8: budgets ────────────────────────────────────

    @strawberry.field
    async def update_budget(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: BudgetUpdateInput,
    ) -> Budget:
        """Update budget settings. REST twin: PATCH .../budget (Admin+)."""
        return await resolve_update_budget(info, str(workspace_id), input)

    # ─── PR 8: evaluations ────────────────────────────────

    @strawberry.field
    async def create_evaluation_suite(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: EvaluationSuiteCreateInput,
    ) -> EvaluationSuite:
        """Create an evaluation suite. REST twin: POST .../evaluations/suites."""
        return await resolve_create_evaluation_suite(info, str(workspace_id), input)

    @strawberry.field
    async def add_evaluation_test_case(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        suite_id: strawberry.ID,
        input: EvaluationTestCaseInput,
    ) -> EvaluationTestCase:
        """Add a test case to a suite. REST twin: POST .../suites/{id}/test-cases."""
        return await resolve_add_evaluation_test_case(
            info, str(workspace_id), str(suite_id), input
        )

    @strawberry.field
    async def create_evaluation_run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: EvaluationRunCreateInput,
    ) -> EvaluationRun:
        """Create an evaluation run. REST twin: POST .../evaluations/runs."""
        return await resolve_create_evaluation_run(info, str(workspace_id), input)

    @strawberry.field
    async def add_evaluation_result(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        run_id: strawberry.ID,
        input: EvaluationResultInput,
    ) -> EvaluationResult:
        """Record an eval result for a run. REST twin: POST .../runs/{id}/results."""
        return await resolve_add_evaluation_result(
            info, str(workspace_id), str(run_id), input
        )

    @strawberry.field
    async def complete_evaluation_run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        run_id: strawberry.ID,
    ) -> EvaluationRun:
        """Mark an eval run completed and compute its summary. REST twin: POST .../runs/{id}/complete."""
        return await resolve_complete_evaluation_run(
            info, str(workspace_id), str(run_id)
        )

    @strawberry.field
    async def execute_evaluation_run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        run_id: strawberry.ID,
    ) -> EvaluationRun:
        """Auto-execute every test case in a run and judge the outputs. REST twin: POST .../runs/{id}/execute."""
        return await resolve_execute_evaluation_run(
            info, str(workspace_id), str(run_id)
        )

    # ─── PR 8: A/B tests ──────────────────────────────────

    @strawberry.field
    async def create_ab_test(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: AbTestCreateInput,
    ) -> AbTest:
        """Create an A/B test. REST twin: POST .../ab-tests."""
        return await resolve_create_ab_test(info, str(workspace_id), input)

    @strawberry.field
    async def start_ab_test(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> AbTest:
        """Start an A/B test. REST twin: POST .../ab-tests/{id}/start."""
        return await resolve_start_ab_test(info, str(workspace_id), str(id))

    @strawberry.field
    async def stop_ab_test(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> AbTest:
        """Stop an A/B test. REST twin: POST .../ab-tests/{id}/stop."""
        return await resolve_stop_ab_test(info, str(workspace_id), str(id))

    @strawberry.field
    async def record_ab_test_result(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        test_id: strawberry.ID,
        input: AbTestResultInput,
    ) -> AbTestResult:
        """Record a result for an A/B test variant. REST twin: POST .../ab-tests/{id}/results."""
        return await resolve_record_ab_test_result(
            info, str(workspace_id), str(test_id), input
        )

    @strawberry.field
    async def update_ab_test_variant(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        test_id: strawberry.ID,
        variant_id: strawberry.ID,
        input: AbTestVariantUpdateInput,
    ) -> AbTestVariant:
        """Update a variant. REST twin: PATCH .../ab-tests/{id}/variants/{vid}."""
        return await resolve_update_ab_test_variant(
            info, str(workspace_id), str(test_id), str(variant_id), input
        )

    # ─── PR 8: workflows ──────────────────────────────────

    @strawberry.field
    async def create_workflow(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: WorkflowCreateInput,
    ) -> Workflow:
        """Create a workflow. REST twin: POST .../workflows."""
        return await resolve_create_workflow(info, str(workspace_id), input)

    @strawberry.field
    async def update_workflow(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: WorkflowUpdateInput,
    ) -> Workflow:
        """Update a workflow. REST twin: PUT .../workflows/{id}."""
        return await resolve_update_workflow(info, str(workspace_id), str(id), input)

    @strawberry.field
    async def delete_workflow(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteWorkflowPayload:
        """Delete a workflow and its executions. REST twin: DELETE .../workflows/{id} (Admin+)."""
        return await resolve_delete_workflow(info, str(workspace_id), str(id))

    @strawberry.field
    async def execute_workflow(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input_data: JSON | None = None,
        is_test: bool = False,
        deliver_for_real: bool = False,
        deliver_email_to: str | None = None,
    ) -> WorkflowExecution:
        """Run a workflow once. REST twin: POST .../workflows/{id}/execute."""
        return await resolve_execute_workflow(
            info,
            str(workspace_id),
            str(id),
            input_data,
            is_test=is_test,
            deliver_for_real=deliver_for_real,
            deliver_email_to=deliver_email_to,
        )

    @strawberry.field
    async def run_single_node(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        workflow_id: strawberry.ID,
        execution_id: strawberry.ID,
        node_id: str,
        input_override: JSON | None = None,
    ) -> WorkflowExecution:
        """Re-run one node of a finished execution (canvas C6, plan 7.2).

        REST twin: POST .../workflows/{id}/executions/{eid}/nodes/{nid}/rerun.
        """
        return await resolve_run_single_node(
            info,
            str(workspace_id),
            str(workflow_id),
            str(execution_id),
            node_id,
            input_override=input_override,
        )

    @strawberry.field
    async def start_workflow_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        auto_run: bool = True,
    ) -> WorkflowExecution:
        """Start a pending workflow execution. REST twin: POST .../executions/{id}/start."""
        return await resolve_start_workflow_execution(
            info, str(workspace_id), str(id), auto_run
        )

    @strawberry.field
    async def pause_workflow_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> WorkflowExecution:
        """Pause a running workflow execution. REST twin: POST .../executions/{id}/pause."""
        return await resolve_pause_workflow_execution(
            info, str(workspace_id), str(id)
        )

    @strawberry.field
    async def resume_workflow_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        auto_run: bool = True,
    ) -> WorkflowExecution:
        """Resume a paused workflow execution. REST twin: POST .../executions/{id}/resume."""
        return await resolve_resume_workflow_execution(
            info, str(workspace_id), str(id), auto_run
        )

    @strawberry.field
    async def cancel_workflow_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> WorkflowExecution:
        """Cancel a workflow execution. REST twin: POST .../executions/{id}/cancel."""
        return await resolve_cancel_workflow_execution(
            info, str(workspace_id), str(id)
        )

    @strawberry.field
    async def approve_workflow_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        auto_run: bool = True,
        decision: str | None = None,
        note: str | None = None,
    ) -> WorkflowExecution:
        """Approve a workflow execution waiting on a human. REST twin: POST .../executions/{id}/approve (Admin+)."""
        return await resolve_approve_workflow_execution(
            info, str(workspace_id), str(id), auto_run, decision, note
        )

    @strawberry.field
    async def create_workflow_webhook_token(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> CreateWorkflowWebhookTokenPayload:
        """Mint a webhook token for a workflow. REST twin: POST .../workflows/{id}/webhook-token (Admin+)."""
        return await resolve_create_workflow_webhook_token(
            info, str(workspace_id), str(id)
        )

    # ─── PR 8: artifacts ──────────────────────────────────

    @strawberry.field
    async def create_artifact(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: ArtifactCreateInput,
    ) -> Artifact:
        """Create artifact metadata. REST twin: POST .../artifacts."""
        return await resolve_create_artifact(info, str(workspace_id), input)

    @strawberry.field
    async def update_artifact(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: ArtifactUpdateInput,
    ) -> Artifact:
        """Update artifact metadata. REST twin: PUT .../artifacts/{id}."""
        return await resolve_update_artifact(info, str(workspace_id), str(id), input)

    @strawberry.field
    async def delete_artifact(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> DeleteArtifactPayload:
        """Delete an artifact. REST twin: DELETE .../artifacts/{id} (Admin+)."""
        return await resolve_delete_artifact(info, str(workspace_id), str(id))

    # ─── PR 8: gallery ────────────────────────────────────

    @strawberry.field
    async def clone_gallery_agent(
        self,
        info: Info[GraphQLContext, None],
        id: strawberry.ID,
        workspace_id: strawberry.ID | None = None,
    ) -> Agent:
        """Clone a gallery agent into my workspace. REST twin: POST .../gallery/{id}/clone."""
        return await resolve_clone_gallery_agent(
            info, str(id), str(workspace_id) if workspace_id else None
        )

    # ─── PR 8: runs ───────────────────────────────────────

    @strawberry.field
    async def cancel_run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> Run:
        """Cancel a run. REST twin: POST .../agent-runs/{id}/cancel."""
        return await resolve_cancel_run(info, str(workspace_id), str(id))

    @strawberry.field
    async def continue_run(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        input: ContinueRunInput,
    ) -> ContinueRunPayload:
        """Answer an approval prompt, or resume a paused run. REST twin: POST .../agent-runs/{id}/continue."""
        return await resolve_continue_run(info, str(workspace_id), str(id), input)

    @strawberry.field
    async def run_agent(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        agent_id: strawberry.ID,
        input: str,
        mode: str = "sync",
        session_id: str | None = None,
        user_id: str | None = None,
        webhook_url: str | None = None,
        trigger_source: str | None = None,
        max_turns: int | None = None,
        max_tokens_total: int | None = None,
        max_cost_usd: float | None = None,
    ) -> RunInvocationPayload:
        """Run an agent, sync or background. REST twin: POST .../agents/{id}/runs."""
        return await resolve_run_agent(
            info, str(workspace_id), str(agent_id), input,
            mode=mode, session_id=session_id, user_id=user_id,
            webhook_url=webhook_url, trigger_source=trigger_source,
            max_turns=max_turns, max_tokens_total=max_tokens_total,
            max_cost_usd=max_cost_usd,
        )

    @strawberry.field
    async def run_orchestrator(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        orchestrator_id: strawberry.ID,
        input: str,
        mode: str = "sync",
        session_id: str | None = None,
        user_id: str | None = None,
        webhook_url: str | None = None,
        trigger_source: str | None = None,
        max_handoffs: int | None = None,
        max_turns: int | None = None,
        max_tokens_total: int | None = None,
        max_cost_usd: float | None = None,
    ) -> RunInvocationPayload:
        """Run an orchestrator, sync or background. REST twin: POST .../orchestrators/{id}/runs."""
        return await resolve_run_orchestrator(
            info, str(workspace_id), str(orchestrator_id), input,
            mode=mode, session_id=session_id, user_id=user_id,
            webhook_url=webhook_url, trigger_source=trigger_source,
            max_handoffs=max_handoffs, max_turns=max_turns,
            max_tokens_total=max_tokens_total, max_cost_usd=max_cost_usd,
        )

    @strawberry.field
    async def run_team(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        team_id: strawberry.ID,
        input: str,
        mode: str = "sync",
        session_id: str | None = None,
        user_id: str | None = None,
        webhook_url: str | None = None,
        trigger_source: str | None = None,
        max_handoffs: int | None = None,
        max_turns: int | None = None,
        max_tokens_total: int | None = None,
        max_cost_usd: float | None = None,
    ) -> RunInvocationPayload:
        """Run a team, sync or background. REST twin: POST .../teams/{id}/runs."""
        return await resolve_run_team(
            info, str(workspace_id), str(team_id), input,
            mode=mode, session_id=session_id, user_id=user_id,
            webhook_url=webhook_url, trigger_source=trigger_source,
            max_handoffs=max_handoffs, max_turns=max_turns,
            max_tokens_total=max_tokens_total, max_cost_usd=max_cost_usd,
        )

    @strawberry.field
    async def invoke_mcp_tool(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        server_id: strawberry.ID,
        tool_name: str,
        args: JSON | None = None,
    ) -> InvokeMcpToolPayload:
        """Call one tool on an MCP server in this workspace."""
        return await resolve_invoke_mcp_tool(
            info, str(workspace_id), str(server_id), tool_name, args
        )

    # ─── PR 8: legacy executions ──────────────────────────

    @strawberry.field
    async def create_agent_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        agent_id: strawberry.ID,
        input: AgentExecutionCreateInput | None = None,
        auto_start: bool = True,
    ) -> AgentExecution:
        """Create an execution for an agent. REST twin: POST .../agents/{id}/executions."""
        return await resolve_create_agent_execution(
            info, str(workspace_id), str(agent_id), input, auto_start
        )

    @strawberry.field
    async def start_agent_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        auto_run: bool = True,
    ) -> AgentExecution:
        """Start an execution. REST twin: POST .../agents/executions/{id}/start."""
        return await resolve_start_agent_execution(
            info, str(workspace_id), str(id), auto_run
        )

    @strawberry.field
    async def pause_agent_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> AgentExecution:
        """Pause an execution. REST twin: POST .../agents/executions/{id}/pause."""
        return await resolve_pause_agent_execution(info, str(workspace_id), str(id))

    @strawberry.field
    async def resume_agent_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
        auto_run: bool = True,
    ) -> AgentExecution:
        """Resume an execution. REST twin: POST .../agents/executions/{id}/resume."""
        return await resolve_resume_agent_execution(
            info, str(workspace_id), str(id), auto_run
        )

    @strawberry.field
    async def cancel_agent_execution(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        id: strawberry.ID,
    ) -> AgentExecution:
        """Cancel an execution. REST twin: POST .../agents/executions/{id}/cancel."""
        return await resolve_cancel_agent_execution(info, str(workspace_id), str(id))

    # ─── PR 8: memory ─────────────────────────────────────

    @strawberry.field
    async def store_memory(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: MemoryEntryCreateInput,
        agent_id: strawberry.ID | None = None,
    ) -> MemoryEntry:
        """Store a memory entry. REST twin: POST .../memory."""
        return await resolve_store_memory(
            info, str(workspace_id), input, str(agent_id) if agent_id else None
        )

    @strawberry.field
    async def clear_session_memory(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        session_id: str,
    ) -> ClearSessionMemoryPayload:
        """Delete all memory for a session. REST twin: DELETE .../memory/session/{session_id}."""
        return await resolve_clear_session_memory(
            info, str(workspace_id), session_id
        )

    @strawberry.field
    async def consolidate_memory(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        session_id: str | None = None,
        agent_id: strawberry.ID | None = None,
        max_entries: int = 50,
    ) -> ConsolidateMemoryPayload:
        """Summarize old memories into one summary entry. REST twin: POST .../memory/consolidate (Admin+)."""
        return await resolve_consolidate_memory(
            info,
            str(workspace_id),
            session_id=session_id,
            agent_id=str(agent_id) if agent_id else None,
            max_entries=max_entries,
        )

    @strawberry.field
    async def delete_memory_entry(
        self, info: Info[GraphQLContext, None], id: strawberry.ID
    ) -> DeleteMemoryEntryPayload:
        """Delete one memory entry. REST twin: DELETE /memory/{entry_id}."""
        return await resolve_delete_memory_entry(info, str(id))

    # ─── PR 8: telemetry ──────────────────────────────────

    @strawberry.field
    async def record_telemetry_event(
        self,
        info: Info[GraphQLContext, None],
        workspace_id: strawberry.ID,
        input: TelemetryEventCreateInput,
        execution_id: strawberry.ID | None = None,
    ) -> TelemetryEvent:
        """Record a telemetry event. REST twin: POST .../telemetry/events."""
        return await resolve_record_telemetry_event(
            info,
            str(workspace_id),
            input,
            str(execution_id) if execution_id else None,
        )

    # ─── PR 8: admin ──────────────────────────────────────

    @strawberry.field
    async def update_admin_settings(
        self, info: Info[GraphQLContext, None], input: AdminSettingsInput
    ) -> AdminSettings:
        """Save deployment settings. REST twin: PATCH /admin/settings (superuser)."""
        return await resolve_update_admin_settings(info, input)

    @strawberry.field
    async def reset_user_two_factor(
        self, info: Info[GraphQLContext, None], user_id: strawberry.ID
    ) -> ResetUserTwoFactorPayload:
        """Clear a user's TOTP so they can sign in with just a password. REST twin: POST /admin/users/{id}/2fa/reset (superuser)."""
        return await resolve_reset_user_two_factor(info, str(user_id))

    @strawberry.field
    async def update_storage_settings(
        self, info: Info[GraphQLContext, None], input: StorageSettingsInput
    ) -> StorageSettings:
        """Save object storage settings. REST twin: PATCH /admin/settings/storage (superuser)."""
        return await resolve_update_storage_settings(info, input)

    @strawberry.field
    async def test_storage_settings(
        self, info: Info[GraphQLContext, None]
    ) -> StorageTestResult:
        """Probe the configured object backend end to end. REST twin: POST /admin/settings/storage/test (superuser)."""
        return await resolve_test_storage_settings(info)

    # ─── PR 8: users ──────────────────────────────────────

    @strawberry.field
    async def delete_current_user(
        self, info: Info[GraphQLContext, None]
    ) -> DeleteUserPayload:
        """Permanently delete my own account and all my data. REST twin: DELETE /users/me."""
        return await resolve_delete_current_user(info)

    @strawberry.field
    async def update_user(
        self,
        info: Info[GraphQLContext, None],
        id: strawberry.ID,
        input: UserUpdateInput,
    ) -> User:
        """Update a user profile. REST twin: PATCH /users/{id} (self or superuser)."""
        return await resolve_update_user(info, str(id), input)

    @strawberry.field
    async def delete_user(
        self, info: Info[GraphQLContext, None], id: strawberry.ID
    ) -> DeleteUserPayload:
        """Soft-delete a user. REST twin: DELETE /users/{id} (superuser)."""
        return await resolve_delete_user(info, str(id))


    # ─── Phase 1: auth ────────────────────────────────────

    @strawberry.field
    async def local_signin(
        self, info: Info[GraphQLContext, None], email: str, password: str
    ) -> AuthPayload:
        """Sign in with email/password. REST twin: POST /auth/local/signin."""
        return await resolve_local_signin(info, email, password)

    @strawberry.field
    async def local_signup(
        self,
        info: Info[GraphQLContext, None],
        email: str,
        password: str,
        full_name: str | None = None,
    ) -> AuthPayload:
        """Create a local account. REST twin: POST /auth/local/signup."""
        return await resolve_local_signup(info, email, password, full_name)

    @strawberry.field
    async def firebase_signin(
        self, info: Info[GraphQLContext, None], id_token: str
    ) -> AuthPayload:
        """Exchange a Firebase ID token. REST twin: POST /auth/firebase."""
        return await resolve_firebase_signin(info, id_token)

    @strawberry.field
    async def refresh_session(
        self, info: Info[GraphQLContext, None], refresh_token: str
    ) -> AuthPayload:
        """Rotate a refresh token. REST twin: POST /auth/refresh."""
        return await resolve_refresh_session(info, refresh_token)

    @strawberry.field
    async def logout(self, info: Info[GraphQLContext, None]) -> LogoutPayload:
        """Revoke the current session. REST twin: POST /auth/logout."""
        return await resolve_logout(info)

    @strawberry.field
    async def logout_all(self, info: Info[GraphQLContext, None]) -> LogoutPayload:
        """Revoke every session. REST twin: POST /auth/logout-all."""
        return await resolve_logout_all(info)

    @strawberry.field
    async def two_factor_challenge(
        self, info: Info[GraphQLContext, None], challenge_token: str, code: str
    ) -> AuthPayload:
        """Second login step. REST twin: POST /auth/2fa/challenge."""
        return await resolve_two_factor_challenge(info, challenge_token, code)

    @strawberry.field
    async def two_factor_setup(
        self, info: Info[GraphQLContext, None], challenge_token: str | None = None
    ) -> TwoFactorSetupPayload:
        """Start TOTP setup. REST twin: POST /auth/2fa/setup."""
        return await resolve_two_factor_setup(info, challenge_token)

    @strawberry.field
    async def two_factor_verify_setup(
        self,
        info: Info[GraphQLContext, None],
        code: str,
        challenge_token: str | None = None,
    ) -> TwoFactorVerifySetupPayload:
        """Confirm TOTP setup. REST twin: POST /auth/2fa/verify-setup."""
        return await resolve_two_factor_verify_setup(info, code, challenge_token)

    @strawberry.field
    async def two_factor_disable(
        self, info: Info[GraphQLContext, None], code: str
    ) -> TwoFactorDisablePayload:
        """Turn TOTP off. REST twin: POST /auth/2fa/disable."""
        return await resolve_two_factor_disable(info, code)

    @strawberry.field
    async def two_factor_regenerate_backup_codes(
        self, info: Info[GraphQLContext, None]
    ) -> BackupCodesPayload:
        """Fresh backup codes. REST twin: POST /auth/2fa/backup-codes/regenerate."""
        return await resolve_two_factor_regenerate_backup_codes(info)

    # ─── Phase 1: setup and demo ──────────────────────────

    @strawberry.field
    async def complete_setup(
        self, info: Info[GraphQLContext, None], input: CompleteSetupInput
    ) -> CompleteSetupPayload:
        """Complete first-run setup. REST twin: POST /admin/setup."""
        return await resolve_complete_setup(info, input)

    @strawberry.field
    async def demo_chat(
        self,
        info: Info[GraphQLContext, None],
        agent_id: strawberry.ID,
        messages: list[DemoChatMessageInput],
    ) -> DemoChatPayload:
        """Chat with a demo agent. REST twin: POST /demo/chat."""
        return await resolve_demo_chat(info, str(agent_id), messages)

    @strawberry.field
    async def seed_demo(self, info: Info[GraphQLContext, None]) -> DemoSeedPayload:
        """Seed my demo workspace. REST twin: POST /demo/seed."""
        return await resolve_seed_demo(info)

    @strawberry.field
    async def reset_demo(self, info: Info[GraphQLContext, None]) -> DemoSeedPayload:
        """Reset the public demo. REST twin: POST /demo/reset (superuser)."""
        return await resolve_reset_demo(info)

def _build_schema() -> strawberry.Schema:
    # Introspection is open to signed-in and API-key callers so an
    # external AI can discover the schema, and blocked for guests
    # (AuthenticatedIntrospectionExtension in extensions.py).
    # The query limits (PR 10) apply in both modes: depth cap via
    # Strawberry's QueryDepthLimiter, complexity budget via
    # QueryComplexityLimiter (app/graphql/limits.py). Both reject
    # during validation, before any resolver runs. Extensions are
    # passed as factories (not instances): Strawberry builds a fresh
    # extension per request, and passing instances is deprecated.
    extensions = [
        QuotaErrorExtension,
        AuthenticatedIntrospectionExtension,
        lambda: QueryDepthLimiter(max_depth=MAX_QUERY_DEPTH, callback=log_query_depths),
        lambda: QueryComplexityLimiter(max_complexity=MAX_QUERY_COMPLEXITY),
    ]
    return strawberry.Schema(
        query=Query,
        mutation=Mutation,
        config=StrawberryConfig(auto_camel_case=True, relay_max_results=100),
        extensions=extensions,
    )


schema = _build_schema()
