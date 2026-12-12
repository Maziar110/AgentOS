"""GraphQL query resolvers, one module per domain (PR 6)."""

from app.graphql.queries.ab_testing import (
    resolve_ab_test,
    resolve_ab_test_results,
    resolve_ab_test_variants,
    resolve_ab_tests,
)
from app.graphql.queries.admin import (
    resolve_admin_settings,
    resolve_demo_workspace,
    resolve_setup_status,
    resolve_sso_config,
    resolve_storage_settings,
    resolve_two_factor_status,
    resolve_user,
    resolve_user_lookup,
    resolve_users,
)
from app.graphql.queries.agents import resolve_agent, resolve_agents
from app.graphql.queries.artifacts import resolve_artifact, resolve_artifacts
from app.graphql.queries.budgets import (
    resolve_budget,
    resolve_cost_breakdown,
    resolve_cost_summary,
)
from app.graphql.queries.dashboard import (
    resolve_dashboard_stats,
    resolve_workspace_stats,
)
from app.graphql.queries.evaluations import (
    resolve_evaluation_regression,
    resolve_evaluation_run,
    resolve_evaluation_runs,
    resolve_evaluation_suite,
    resolve_evaluation_suites,
)
from app.graphql.queries.gallery import (
    resolve_gallery_agent,
    resolve_gallery_agents,
)
from app.graphql.queries.mcp import (
    resolve_instance_mcp_servers,
    resolve_mcp_calls,
    resolve_mcp_costs,
    resolve_mcp_gateway_tools,
    resolve_mcp_marketplace,
    resolve_mcp_models,
    resolve_mcp_server,
    resolve_mcp_servers,
)
from app.graphql.queries.memory import (
    resolve_memory_entries,
    resolve_memory_entry,
    resolve_memory_session,
    resolve_memory_sessions,
    resolve_search_memory,
)
from app.graphql.queries.orchestrators import (
    resolve_orchestrator,
    resolve_orchestrators,
)
from app.graphql.queries.prompts import (
    resolve_prompt,
    resolve_prompt_version,
    resolve_prompt_versions,
    resolve_prompts,
    resolve_public_prompts,
    resolve_render_prompt,
)
from app.graphql.queries.providers import (
    resolve_detect_provider,
    resolve_provider,
    resolve_providers,
    resolve_workspace_provider_overrides,
)
from app.graphql.queries.runs import (
    resolve_agent_run,
    resolve_agent_runs,
    resolve_execution_trace,
    resolve_orchestrator_run,
    resolve_orchestrator_runs,
    resolve_run,
    resolve_runs,
    resolve_team_run,
    resolve_team_runs,
)
from app.graphql.queries.schedules import (
    resolve_run_schedule,
    resolve_run_schedules,
)
from app.graphql.queries.secrets import (
    resolve_api_keys,
    resolve_secret,
    resolve_secrets,
)
from app.graphql.queries.team import (
    resolve_invites,
    resolve_member_role,
    resolve_my_invites,
    resolve_team_activity,
    resolve_team_activity_stats,
)
from app.graphql.queries.teams import resolve_team, resolve_teams
from app.graphql.queries.telemetry import (
    resolve_audit_logs,
    resolve_telemetry_events,
    resolve_telemetry_stats,
)
from app.graphql.queries.tools import (
    resolve_mcp_tools,
    resolve_public_tools,
    resolve_tool,
    resolve_tool_executions,
    resolve_tools,
)
from app.graphql.queries.webhooks import (
    resolve_webhook_deliveries,
    resolve_webhook_log,
    resolve_webhook_logs,
    resolve_webhook_subscription,
    resolve_webhook_subscriptions,
)
from app.graphql.queries.workflows import (
    resolve_workflow,
    resolve_workflow_execution,
    resolve_workflow_executions,
    resolve_workflows,
)
from app.graphql.queries.workspaces import resolve_workspace, resolve_workspaces

__all__ = [
    "resolve_ab_test",
    "resolve_ab_test_results",
    "resolve_ab_test_variants",
    "resolve_ab_tests",
    "resolve_admin_settings",
    "resolve_agent",
    "resolve_agent_run",
    "resolve_agent_runs",
    "resolve_agents",
    "resolve_api_keys",
    "resolve_artifact",
    "resolve_artifacts",
    "resolve_audit_logs",
    "resolve_budget",
    "resolve_cost_breakdown",
    "resolve_cost_summary",
    "resolve_dashboard_stats",
    "resolve_demo_workspace",
    "resolve_detect_provider",
    "resolve_evaluation_regression",
    "resolve_evaluation_run",
    "resolve_evaluation_runs",
    "resolve_evaluation_suite",
    "resolve_evaluation_suites",
    "resolve_execution_trace",
    "resolve_gallery_agent",
    "resolve_gallery_agents",
    "resolve_instance_mcp_servers",
    "resolve_invites",
    "resolve_mcp_calls",
    "resolve_mcp_costs",
    "resolve_mcp_gateway_tools",
    "resolve_mcp_marketplace",
    "resolve_mcp_models",
    "resolve_mcp_server",
    "resolve_mcp_servers",
    "resolve_mcp_tools",
    "resolve_member_role",
    "resolve_memory_entries",
    "resolve_memory_entry",
    "resolve_memory_session",
    "resolve_memory_sessions",
    "resolve_my_invites",
    "resolve_orchestrator",
    "resolve_orchestrator_run",
    "resolve_orchestrator_runs",
    "resolve_run",
    "resolve_runs",
    "resolve_orchestrators",
    "resolve_prompt",
    "resolve_prompt_version",
    "resolve_prompt_versions",
    "resolve_prompts",
    "resolve_provider",
    "resolve_providers",
    "resolve_public_prompts",
    "resolve_public_tools",
    "resolve_render_prompt",
    "resolve_run_schedule",
    "resolve_run_schedules",
    "resolve_search_memory",
    "resolve_secret",
    "resolve_secrets",
    "resolve_setup_status",
    "resolve_sso_config",
    "resolve_storage_settings",
    "resolve_team",
    "resolve_team_activity",
    "resolve_team_activity_stats",
    "resolve_team_run",
    "resolve_team_runs",
    "resolve_teams",
    "resolve_telemetry_events",
    "resolve_telemetry_stats",
    "resolve_tool",
    "resolve_tool_executions",
    "resolve_tools",
    "resolve_two_factor_status",
    "resolve_user",
    "resolve_user_lookup",
    "resolve_users",
    "resolve_webhook_deliveries",
    "resolve_webhook_log",
    "resolve_webhook_logs",
    "resolve_webhook_subscription",
    "resolve_webhook_subscriptions",
    "resolve_workflow",
    "resolve_workflow_execution",
    "resolve_workflow_executions",
    "resolve_workflows",
    "resolve_workspace",
    "resolve_workspace_provider_overrides",
    "resolve_workspace_stats",
    "resolve_workspaces",
]
