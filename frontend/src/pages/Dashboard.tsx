import { useState, useEffect, useRef } from 'react'
import { keepPreviousData, useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  ActivityIcon, ArchiveIcon, ArrowRightIcon, BotIcon,
  CheckIcon, CheckCircleIcon, CpuIcon, FileTextIcon, GlobeIcon, KeyIcon, LogInIcon, LogoIcon,
  RocketIcon, SparklesIcon, UsersIcon, WorkflowIcon, WrenchIcon, DollarSignIcon,
} from '@/components/Icons'
import api from '@/services/api'
import {
  DASHBOARD_WINDOW_DAYS,
  fetchAgents,
  fetchDashboardStats,
  fetchPrompts,
  fetchTools,
  fetchWorkflows,
  isGraphQLUnauthenticatedError,
} from '@/services/graphql'
import type { DashboardStatsQuery } from '@/graphql/generated'
import { toast } from '@/stores/toastStore'
import { useAuthStore } from '@/stores/authStore'
import { useWorkspaceStore } from '@/stores/workspaceStore'
import { isLocalMode } from '@/utils/localMode'
import { useIsGuest } from '@/utils/guest'
import { raceTransports } from '@/utils/raceTransports'
import { fetchDemoWorkspace, type DemoAgent } from '@/services/demo'
import { useDemoWorkspace } from '@/hooks/useDemoWorkspace'
import { pickDefaultWorkspace } from '@/utils/defaultWorkspace'
import DemoChat from '@/components/DemoChat'
import MyInvites from '@/components/MyInvites'
import { cn } from '@/utils/cn'
import { apiErrorDetail, apiErrorStatus, describeFailure, errorMessage, isQuotaFailure, QUOTA_MESSAGE, type FailureDetail } from '../utils/apiError'
import { ListErrorCard } from '@/components/StaleBadge'
import { keys } from '@/api/keys'

// ─── REST fallback for dashboard stats ───────────────────────────
// The REST twin GET /api/v1/dashboard/stats returns the same payload
// in snake_case. It is the pre-GraphQL code path that rendered this
// page fine for months, and it is what the Dashboard falls back to
// when the GraphQL request fails or times out, so one stuck query can
// never brick the page again. The mapper below converts the REST
// payload into the GraphQL shape, so the render code below never
// knows which transport answered.
type RestRecentRun = {
  run_id: string
  agent_id: string
  agent_name?: string | null
  status?: string | null
  model?: string | null
  total_tokens?: number | null
  cost_usd?: number | null
  failed_calls?: number | null
  created_at?: string | null
}

type RestWorkspaceStats = {
  agent_count?: number | null
  workflow_count?: number | null
  prompt_count?: number | null
  tool_count?: number | null
  team_count?: number | null
  secret_count?: number | null
  artifact_count?: number | null
  telemetry_events?: number | null
  telemetry_errors?: number | null
  call_count?: number | null
  failed_call_count?: number | null
  total_tokens?: number | null
  total_cost_usd?: number | null
  run_count?: number | null
  recent_runs?: RestRecentRun[] | null
}

type RestDashboardStats = {
  workspaces?: { id: string; name: string; role?: string | null; created_at?: string | null }[] | null
  workspace_count?: number | null
  demo_workspace?: { id: string; name: string } | null
  model_count?: number | null
  call_count?: number | null
  failed_call_count?: number | null
  total_tokens?: number | null
  total_cost_usd?: number | null
  key_count?: number | null
  configured_providers?: number | null
  first_ws?: string | null
  is_guest?: boolean | null
  is_demo?: boolean | null
  demo_available?: boolean | null
  workspace?: RestWorkspaceStats | null
}

function restStatsToGraphQL(
  r: RestDashboardStats,
): DashboardStatsQuery['dashboardStats'] {
  const ws = r.workspace ?? null
  return {
    workspaces: (r.workspaces ?? []).map((w) => ({
      id: w.id,
      name: w.name,
      role: w.role ?? null,
      createdAt: w.created_at ?? null,
    })),
    workspaceCount: r.workspace_count ?? 0,
    demoWorkspace: r.demo_workspace
      ? { id: r.demo_workspace.id, name: r.demo_workspace.name }
      : null,
    modelCount: r.model_count ?? 0,
    callCount: r.call_count ?? 0,
    failedCallCount: r.failed_call_count ?? 0,
    totalTokens: r.total_tokens ?? 0,
    totalCostUsd: r.total_cost_usd ?? 0,
    keyCount: r.key_count ?? 0,
    configuredProviders: r.configured_providers ?? 0,
    firstWs: r.first_ws ?? null,
    isGuest: r.is_guest ?? false,
    isDemo: r.is_demo ?? false,
    demoAvailable: r.demo_available ?? false,
    workspace: ws
      ? {
          agentCount: ws.agent_count ?? 0,
          workflowCount: ws.workflow_count ?? 0,
          promptCount: ws.prompt_count ?? 0,
          toolCount: ws.tool_count ?? 0,
          teamCount: ws.team_count ?? 0,
          secretCount: ws.secret_count ?? 0,
          artifactCount: ws.artifact_count ?? 0,
          telemetryEvents: ws.telemetry_events ?? 0,
          telemetryErrors: ws.telemetry_errors ?? 0,
          callCount: ws.call_count ?? 0,
          failedCallCount: ws.failed_call_count ?? 0,
          totalTokens: ws.total_tokens ?? 0,
          totalCostUsd: ws.total_cost_usd ?? 0,
          runCount: ws.run_count ?? 0,
          recentRuns: (ws.recent_runs ?? []).map((run) => ({
            runId: run.run_id,
            agentId: run.agent_id,
            agentName: run.agent_name ?? null,
            status: run.status ?? null,
            model: run.model ?? '',
            totalTokens: run.total_tokens ?? 0,
            costUsd: run.cost_usd ?? 0,
            failedCalls: run.failed_calls ?? 0,
            createdAt: run.created_at ?? null,
          })),
        }
      : null,
  }
}

// The REST endpoint validates workspace_id as a UUID, the GraphQL
// field does not. A stale persisted selection that is not a UUID
// would 422 the fallback, so leave it off and let the backend heal
// to the default workspace instead.
const UUID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

// Thrown when both dashboard transports fail: carries the underlying
// failure of each, so the error card can say what actually broke
// instead of a generic "could not load".
class DashboardLoadError extends Error {
  failures: FailureDetail[]
  constructor(graphqlError: unknown, restError: unknown) {
    super('Dashboard load failed')
    this.name = 'DashboardLoadError'
    this.failures = [
      describeFailure('GraphQL query', graphqlError),
      describeFailure('Dashboard stats', restError),
    ]
  }
}

// The failures behind a failed stats query, plus the demo workspace
// failure when the guest demo fetch also failed: for a guest the stats
// 500 is usually the demo workspace being down (quota), so the demo
// line is the actual root cause, not a second unrelated error.
// The failures are used only to decide quota vs generic (and for the
// toast): they are never rendered. Rendering them used to dump the raw
// GraphQL request (query text + variables) on the page.
function dashboardFailures(statsError: unknown, demoError: unknown): FailureDetail[] {
  const failures: FailureDetail[] =
    statsError instanceof DashboardLoadError
      ? [...statsError.failures]
      : statsError
        ? [describeFailure('GraphQL query', statsError)]
        : []
  if (demoError) failures.push(describeFailure('Demo workspace', demoError))
  return failures
}

// (No DashboardError component: both transports failing renders the
// shared ListErrorCard below, one short line plus a retry button. The old card
// listed every failure with its server message, which for GraphQL was
// the raw client error embedding the full query text and variables.)

const QUICK_ACTIONS = [
  { label: 'New Workspace', icon: UsersIcon, color: 'text-primary-400', path: '/workspaces?new=1', hideForGuest: true },
  { label: 'New Agent', icon: BotIcon, color: 'text-emerald-400', path: '/agents?new=1' },
  { label: 'New Workflow', icon: WorkflowIcon, color: 'text-primary-400', path: '/workflows?new=1' },
  { label: 'New Prompt', icon: FileTextIcon, color: 'text-amber-400', path: '/prompts?new=1' },
  { label: 'Add Provider', icon: GlobeIcon, color: 'text-sky-400', path: '/providers?new=1' },
  { label: 'New Tool', icon: WrenchIcon, color: 'text-rose-400', path: '/tools?new=1' },
]

// One stable skeleton while stats load - the dashboard never flashes a
// half-built grid that later swaps to a different layout.
function DashboardSkeleton() {
  return (
    <div className="space-y-8" aria-busy="true">
      <div className="h-24 sm:h-28 rounded-3xl bg-surface-800/40 border border-surface-700/20 animate-pulse" />
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-32 rounded-2xl bg-surface-800/40 border border-surface-700/20 animate-pulse" />
        ))}
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-24 rounded-2xl bg-surface-800/40 border border-surface-700/20 animate-pulse" />
        ))}
      </div>
      <div className="h-40 rounded-2xl bg-surface-800/40 border border-surface-700/20 animate-pulse" />
    </div>
  )
}

// Quick Actions need no stats at all, so they render while the stats
// query is still in flight too: the loading branch shows them under
// the skeleton instead of a bare page, and the loaded page renders
// the same component. Nothing here depends on the query, so both
// paths stay in sync by construction. The old All Domains card grid
// is gone: it duplicated the sidebar link for link, so the sidebar
// is the one place to find those pages now.
function DashboardStaticSections({ isGuest }: { isGuest: boolean }) {
  return (
    <>
      <div className="glass-panel p-6">
        <div className="flex items-center gap-2 mb-4">
          <h2 className="microlabel">Quick Actions</h2>
          <span className="h-px flex-1 bg-white/[0.06]" />
        </div>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          {QUICK_ACTIONS.filter((action) => !(isGuest && action.hideForGuest)).map((action) => (
            <Link
              key={action.label}
              to={action.path}
              className="flex flex-col items-center gap-2 px-3 py-4 rounded-xl bg-surface-800/50 border border-surface-700/30 hover:bg-surface-800 hover:border-surface-600/50 transition-all duration-200 group active:scale-[0.98]"
            >
              <action.icon size={20} className={cn(action.color, 'group-hover:scale-110 transition-transform duration-200')} />
              <span className="text-xs text-surface-400 group-hover:text-surface-200 text-center leading-tight">{action.label}</span>
            </Link>
          ))}
        </div>
      </div>
    </>
  )
}

// How-it-works pipeline shown to guests in the hero
const PIPELINE = [
  { label: 'Prompt', icon: FileTextIcon, color: 'text-amber-400' },
  { label: 'Agent', icon: BotIcon, color: 'text-primary-400' },
  { label: 'Tools', icon: WrenchIcon, color: 'text-sky-400' },
  { label: 'Output', icon: CheckCircleIcon, color: 'text-emerald-400' },
]

const todayLong = new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })

// Hard bound on the dashboard load: past this long with no stats and
// no error, the skeleton gives way to the error card + Retry, so the
// page can never sit on skeletons forever.
export const DASHBOARD_LOAD_DEADLINE_MS = 25_000

export default function Dashboard() {
  const user = useAuthStore((s) => s.user)
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)
  const isGuest = useIsGuest()
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [chatAgent, setChatAgent] = useState<DemoAgent | null>(null)
  // Single source of truth for the active workspace is the persisted store
  // shared with the Sidebar - never a second local copy.
  const selectedWorkspaceId = useWorkspaceStore((s) => s.selectedWorkspaceId)
  const setSelectedWorkspace = useWorkspaceStore((s) => s.setSelectedWorkspace)

  // One-time welcome: snapshot the flag at mount (fresh login), then clear it
  // so navigating away and back - or a refresh - shows the data-first view.
  const [showWelcome] = useState(
    () => useAuthStore.getState().justSignedIn && useAuthStore.getState().isAuthenticated,
  )
  useEffect(() => {
    if (showWelcome) useAuthStore.getState().acknowledgeWelcome()
  }, [showWelcome])

  // One-click demo workspace for first-run users.
  const { mutate: seedDemo, isPending: seeding } = useMutation({
    mutationFn: () => api.post('/demo/seed').then((r) => r.data),
    onSuccess: (data: { id: string; name: string }) => {
      queryClient.invalidateQueries({ queryKey: keys.workspaces })
      queryClient.invalidateQueries({ queryKey: keys.dashboardStats() })
      for (const key of ['agents', 'workflows', 'prompts', 'tools', 'memory', 'secrets', 'artifacts']) {
        queryClient.invalidateQueries({ queryKey: keys.domainInWorkspace(key, data.id) })
        queryClient.invalidateQueries({ queryKey: keys.domain(key) })
      }
      setSelectedWorkspace(data.id)
      navigate(`/workspaces/${data.id}`)
    },
    onError: (err) => {
      if (apiErrorStatus(err) === 401) {
        toast.error(
          'Sign in to load the demo workspace',
          'The demo workspace needs an account. Sign in and try again.',
        )
        navigate('/login?redirect=/dashboard')
      } else {
        toast.error(
          'Could not load the demo workspace',
          apiErrorDetail(err) || errorMessage(err) || 'Please try again.',
        )
      }
    },
  })

  // Guests get the demo workspace (auto-seeded server-side on first
  // visit) so they can chat with the published demo agents. Signed-in
  // users load a real demo workspace with the button below; for guests
  // the button just opens the demo workspace they already have. The
  // hook only fetches for guests: a signed-in user never sees the
  // demo, so the query never fires for them. Shared (key
  // keys.demoWorkspace) with the Layout switchers. Its error is kept
  // for the error card: for a guest the stats failure is usually the
  // demo workspace being down, so the card shows that root cause.
  const { data: demoWorkspace, error: demoError } = useDemoWorkspace()

  const openDemoWorkspace = async () => {
    if (isGuest) {
      const demo = demoWorkspace ?? (await fetchDemoWorkspace())
      if (demo?.id) {
        setSelectedWorkspace(demo.id)
        navigate(`/workspaces/${demo.id}`)
      }
      return
    }
    seedDemo()
  }

  // Guests always read the public demo workspace: the backend heals a
  // null workspace id to it, so keying the stats query on the selected
  // id buys nothing and costs a restart. The demo id lands late (the
  // demo fetch takes seconds on a cold backend), and the moment Layout
  // writes it into the store the query key flips, the in-flight query
  // is discarded, a settled error vanishes back into a skeleton, and
  // the load deadline re-arms. Guests therefore query with null; the
  // workspace id still scopes the list queries below, which start
  // once stats arrive.
  const statsWsId = isGuest ? null : selectedWorkspaceId

  // ─── Dashboard stats - ONE GraphQL query, REST fallback ────────
  // dashboardStats carries the same payload as the old REST aggregate
  // (global totals plus the selected workspace block), already
  // camelCase, so the only mapping left is recentRuns, whose render
  // code reads snake_case keys. The GraphQL request races the REST
  // twin GET /api/v1/dashboard/stats (twin starts once GraphQL is
  // proven slow): a single stuck query used to leave this page on its
  // skeleton forever, with no error and no way back. Auth failures are
  // not retried over REST: the GraphQL client already refreshed once
  // and logged out, and a second 401 would only loop that flow.
  const globalStatsQuery = useQuery({
    queryKey: keys.dashboardStats(statsWsId),
    queryFn: async () => {
      let d: DashboardStatsQuery['dashboardStats']
      // The two transports race, the REST twin starting once GraphQL
      // is proven slow (4s): warm loads cost nothing extra, cold loads
      // cost one wake-up instead of two sequential timeouts. Auth
      // failures are not retried over REST: the GraphQL client already
      // refreshed once and logged out, and a second 401 would only loop
      // that flow.
      try {
        d = await raceTransports(
          () =>
            fetchDashboardStats({
              workspaceId: statsWsId,
              days: DASHBOARD_WINDOW_DAYS,
            }),
          async () => {
            const params: Record<string, string | number> = { days: DASHBOARD_WINDOW_DAYS }
            if (statsWsId && UUID_RE.test(statsWsId)) {
              params.workspace_id = statsWsId
            }
            // Same 10s cap as the GraphQL timeout: the global axios
            // default is 30s, and a slow fallback used to sit on the
            // skeleton for another half minute after GraphQL gave up.
            const res = await api.get<RestDashboardStats>('/dashboard/stats', {
              params,
              timeout: 10_000,
            })
            return restStatsToGraphQL(res.data)
          },
          { isFatalError: isGraphQLUnauthenticatedError },
        )
      } catch (err) {
        if (isGraphQLUnauthenticatedError(err)) throw err
        // Both transports failed: carry both underlying failures so
        // the error card can say what broke, not just "could not load".
        throw new DashboardLoadError(
          err,
          (err as { fallbackError?: unknown }).fallbackError ?? err,
        )
      }
      const workspaces: { id: string; name: string; created_at?: string }[] = (
        d.workspaces ?? []
      ).map((w) => ({
        id: w.id,
        name: w.name,
        created_at: w.createdAt ?? undefined,
      }))
      const rawWs = d.workspace ?? null
      const ws = rawWs
        ? {
            agentCount: rawWs.agentCount ?? 0,
            workflowCount: rawWs.workflowCount ?? 0,
            promptCount: rawWs.promptCount ?? 0,
            toolCount: rawWs.toolCount ?? 0,
            teamCount: rawWs.teamCount ?? 0,
            secretCount: rawWs.secretCount ?? 0,
            artifactCount: rawWs.artifactCount ?? 0,
            telemetryEvents: rawWs.telemetryEvents ?? 0,
            telemetryErrors: rawWs.telemetryErrors ?? 0,
            callCount: rawWs.callCount ?? 0,
            failedCallCount: rawWs.failedCallCount ?? 0,
            totalTokens: rawWs.totalTokens ?? 0,
            totalCost: rawWs.totalCostUsd ?? 0,
            runCount: rawWs.runCount ?? 0,
            recentRuns: (rawWs.recentRuns ?? []).map((r) => ({
              run_id: r.runId,
              agent_id: r.agentId,
              agent_name: r.agentName ?? undefined,
              status: r.status ?? undefined,
              model: r.model ?? undefined,
              total_tokens: r.totalTokens ?? 0,
              cost_usd: r.costUsd ?? 0,
              failed_calls: r.failedCalls ?? 0,
              created_at: r.createdAt ?? undefined,
            })),
          }
        : null
      return {
        workspaces,
        workspaceCount: d.workspaceCount ?? 0,
        demoWorkspace: d.demoWorkspace ?? null,
        modelCount: d.modelCount ?? 0,
        callCount: d.callCount ?? 0,
        failedCallCount: d.failedCallCount ?? 0,
        totalTokens: d.totalTokens ?? 0,
        totalCost: d.totalCostUsd ?? 0,
        keyCount: d.keyCount ?? 0,
        configuredProviders: d.configuredProviders ?? 0,
        firstWs: d.firstWs ?? (workspaces.length > 0 ? workspaces[0].id : null),
        ws,
      }
    },
    // No react-query retry: the queryFn already tries two transports
    // (GraphQL, then REST) and each is capped at 10s, so a retry would
    // just replay the whole 20s sequence. The error card + Retry button
    // is the recovery path. placeholderData keeps the last good numbers
    // on screen while a refetch runs (workspace switch, refocus), so
    // the page never drops back to a bare skeleton for data it had.
    retry: false,
    // A settled failure stays failed until the user hits Retry: a
    // refetch on window focus used to flip the error card back to the
    // skeleton, so the toast fired and no card was ever seen.
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
    placeholderData: keepPreviousData,
    staleTime: 30_000,
  })

  const stats = globalStatsQuery.data

  // Both transports failed: tell the user once with a toast and show
  // the compact error card below. The raw error goes to the console
  // only, never to the page: its message embeds the full GraphQL query
  // and variables, which is the dump the dashboard showed on Dec 9.
  const statsFailures = dashboardFailures(globalStatsQuery.error, demoError)
  const statsIsQuota = statsFailures.some(isQuotaFailure)
  // A settled failure sticks until the user retries or data arrives:
  // the query going pending again (a refetch, a workspace heal, a
  // late demo id) used to unmount the error card and put the skeleton
  // back, so the toast fired and no card was ever seen.
  const [statsFailed, setStatsFailed] = useState(false)
  useEffect(() => {
    if (globalStatsQuery.isError) setStatsFailed(true)
    else if (globalStatsQuery.data) setStatsFailed(false)
  }, [globalStatsQuery.isError, globalStatsQuery.data])
  useEffect(() => {
    if (!globalStatsQuery.isError) return
    console.error('Dashboard stats failed', globalStatsQuery.error)
    toast.error(
      'Dashboard could not load',
      statsIsQuota ? QUOTA_MESSAGE : 'Try again in a moment.',
    )
  }, [globalStatsQuery.isError, globalStatsQuery.error, statsIsQuota])

  // Load deadline: the stats query has a 10s GraphQL cap plus a 10s
  // REST fallback, so it should settle by ~20s. If it is still pending
  // past the deadline something hung beyond both caps - stop showing
  // the skeleton and show the error card instead (see the !stats
  // branch below). Mount-scoped, not pending-scoped: the old timer
  // re-armed on every refetch, so a query that restarted mid-flight
  // (late demo id, workspace heal) got a fresh 25s of skeleton and
  // the page could sit there past the deadline forever. Only an
  // explicit Retry re-arms it.
  const [loadTimedOut, setLoadTimedOut] = useState(false)
  const deadlineRef = useRef<{ timer: number | null; fired: boolean }>({
    timer: null,
    fired: false,
  })
  useEffect(() => {
    if (stats || loadTimedOut || deadlineRef.current.fired || deadlineRef.current.timer !== null) return
    deadlineRef.current.timer = window.setTimeout(() => {
      deadlineRef.current.timer = null
      deadlineRef.current.fired = true
      setLoadTimedOut(true)
    }, DASHBOARD_LOAD_DEADLINE_MS)
    // No cleanup: the deadline must survive re-renders and query
    // restarts. The unmount effect below clears it.
  }, [stats, loadTimedOut])
  useEffect(
    () => () => {
      if (deadlineRef.current.timer !== null) window.clearTimeout(deadlineRef.current.timer)
    },
    [],
  )
  const retryStatsLoad = () => {
    deadlineRef.current = { timer: null, fired: false }
    setLoadTimedOut(false)
    setStatsFailed(false)
    void globalStatsQuery.refetch()
  }

  // The Agents and Workflows cards read the same list queries the
  // list pages render (same cache keys), so the numbers can never
  // disagree with the lists: the stats aggregate and the list fetch
  // refresh at different times, and the dashboard used to show 8
  // agents next to a 6-agent list. While the lists load, the stats
  // numbers stand in so the cards never flash 0. Prompts, Tools and
  // Artifacts get the same treatment: their aggregate counts came
  // from raw collection counts that kept counting soft-deleted rows
  // the list pages had already dropped, so the dashboard showed 3
  // prompts / 13 tools / 1 artifact next to 0 / 10 / 0 lists, and
  // the numbers changed between loads as the workspace selection
  // healed. The Tools query is the workspace tab's own query
  // (active tools, workspace plus public, same key and args), and
  // the Artifacts query is the page's unfiltered REST list.
  const listWsId = selectedWorkspaceId || stats?.firstWs || ''
  const { data: agentsList } = useQuery({
    queryKey: keys.agents(listWsId),
    queryFn: () => fetchAgents({ workspaceId: listWsId }),
    enabled: !!listWsId,
  })
  const { data: workflowsList } = useQuery({
    queryKey: keys.workflows(listWsId),
    queryFn: () => fetchWorkflows({ workspaceId: listWsId }),
    enabled: !!listWsId,
  })
  const { data: promptsList } = useQuery({
    queryKey: keys.prompts(listWsId),
    queryFn: () => fetchPrompts({ workspaceId: listWsId }),
    enabled: !!listWsId,
  })
  const { data: toolsList } = useQuery({
    queryKey: keys.tools(listWsId, false),
    queryFn: () => fetchTools({ workspaceId: listWsId, includeInactive: null }),
    enabled: !!listWsId,
  })
  const { data: artifactsList } = useQuery({
    queryKey: keys.artifacts(listWsId, ''),
    queryFn: () =>
      api
        .get(`/workspaces/${listWsId}/artifacts/`, { params: { content_type: undefined } })
        .then((r) => r.data),
    enabled: !!listWsId,
  })

  // The resource counts in the workspace block below already come from
  // the same backend function the standalone workspaceStats query
  // reads, so a second query for them was pure duplicate work: an
  // extra GraphQL round trip and a second set of Firestore reads on
  // every dashboard load, for numbers identical to the ones already
  // in hand. The page reads stats.ws directly now.

  // If nothing is selected yet (fresh login, direct deep link) but the user
  // has workspaces, adopt the default own workspace so dashboard + sidebar
  // agree. A persisted selection can also point at a workspace that no
  // longer exists (deleted, or a demo id carried over from a guest
  // session): the dashboard then shows that phantom's zeros until the
  // user re-selects a real workspace. Heal the store to the default own
  // workspace. There is no keep-rule for a demo selection: a signed-in
  // user never stays on the demo, however the selection got there.
  useEffect(() => {
    if (!isAuthenticated || !stats?.workspaceCount || !stats.workspaces?.length) return
    const first = pickDefaultWorkspace(stats.workspaces)
    if (!first) return
    if (!selectedWorkspaceId) {
      setSelectedWorkspace(first.id, 'signed-in')
      return
    }
    if (stats.workspaces.some((w) => w.id === selectedWorkspaceId)) return
    setSelectedWorkspace(first.id, 'signed-in')
  }, [stats, isAuthenticated, selectedWorkspaceId, setSelectedWorkspace])

  // One layout while loading - no swap, no flash. Both transports
  // failed: one short line plus a Retry button, never an eternal
  // skeleton and never the raw error. The quota case names the 13:30
  // IST reset; the toast above already told the user.
  if (globalStatsQuery.isError || (statsFailed && !stats)) {
    return (
      <ListErrorCard
        title="Could not load the dashboard"
        isQuota={statsIsQuota}
        onRetry={retryStatsLoad}
      />
    )
  }
  if (!stats) {
    // A transport that never settles (not even an abort) used to leave
    // this page on its skeleton forever: both transports have 10s caps,
    // but a hung request can outlive them. Past the deadline the
    // skeleton gives way to the same error card + Retry as a settled
    // failure, so the page always resolves to content or a way back.
    if (loadTimedOut) {
      return (
        <ListErrorCard
          title="Could not load the dashboard"
          onRetry={retryStatsLoad}
        />
      )
    }
    // Partial render: the numbers skeleton up top, the static
    // sections below, so the page is usable while stats load
    // instead of a bare skeleton for up to 20s.
    return (
      <div className="space-y-8">
        <DashboardSkeleton />
        <DashboardStaticSections isGuest={isGuest} />
      </div>
    )
  }

  const wsStats = stats.ws
  const wsId = selectedWorkspaceId || stats.firstWs || ''
  const isLoading = globalStatsQuery.isLoading
  // List-derived counts (same source as the list pages); the stats
  // numbers are only the while-loading stand-in, see above.
  const agentCount = agentsList ? agentsList.length : (wsStats?.agentCount ?? 0)
  const workflowCount = workflowsList ? workflowsList.length : (wsStats?.workflowCount ?? 0)
  const promptCount = promptsList ? promptsList.length : (wsStats?.promptCount ?? 0)
  const toolCount = toolsList ? toolsList.length : (wsStats?.toolCount ?? 0)
  const artifactCount = Array.isArray(artifactsList)
    ? artifactsList.length
    : (wsStats?.artifactCount ?? 0)
  // The card and the greeting count every workspace the switcher
  // lists: the user's own, plus the public demo workspace for guests
  // only. A signed-in user never sees the demo, so it never adds to
  // their total. The onboarding logic below keeps using workspaceCount
  // (memberships only).
  const workspaceTotal = stats.workspaceCount + (isGuest && stats.demoWorkspace ? 1 : 0)

  // ─── Onboarding state ─────────────────────────────────────────────
  const isNewUser = isAuthenticated && !isLoading && stats.workspaceCount === 0
  // Guests never see the landing hero or the checklist: they get the demo
  // workspace stats below instead (the third state - empty hero with
  // nothing to do - is removed).
  const showGettingStarted = (!isAuthenticated || isNewUser) && !isGuest
  const established = isAuthenticated && !isNewUser
  // No workspace yet (guest or brand-new user): the compact empty state
  // below is the onboarding entry point, not a marketing hero.

  const checklistSteps = [
    {
      key: 'workspace', label: 'Create a workspace',
      desc: 'Your isolated home for agents, workflows & data',
      icon: UsersIcon, color: 'text-primary-400', path: '/workspaces?new=1',
      done: stats.workspaceCount > 0,
    },
    {
      key: 'provider', label: 'Connect an AI provider',
      desc: 'Add OpenAI, Anthropic or Gemini keys',
      icon: GlobeIcon, color: 'text-sky-400', path: '/providers?new=1',
      done: stats.configuredProviders > 0,
    },
    {
      key: 'agent', label: 'Build your first agent',
      desc: 'Give it a system prompt, tools & memory',
      icon: BotIcon, color: 'text-emerald-400', path: '/agents?new=1',
      done: agentCount > 0,
    },
    {
      key: 'workflow', label: 'Run your first workflow',
      desc: 'Chain steps & approvals into automations',
      icon: WorkflowIcon, color: 'text-primary-400', path: '/workflows?new=1',
      done: workflowCount > 0,
    },
  ]
  const stepsDone = checklistSteps.filter((s) => s.done).length

  // ─── Stat cards (established users with data) ─────────────────────
  const resourceCards = [
    {
      label: 'Workspaces', desc: 'Where your work lives', icon: UsersIcon,
      color: 'from-primary-500 to-primary-600', value: workspaceTotal,
      path: '/workspaces', show: true,
    },
    {
      label: 'Agents', desc: 'AI agents in this workspace', icon: BotIcon,
      color: 'from-emerald-500 to-emerald-600', value: agentCount,
      path: '/agents', show: !!wsId,
    },
    {
      label: 'Workflows', desc: 'Automations & approvals', icon: WorkflowIcon,
      color: 'from-primary-500 to-primary-600', value: workflowCount,
      path: '/workflows', show: !!wsId,
    },
    {
      label: 'Prompts', desc: 'Versioned prompt registry', icon: FileTextIcon,
      color: 'from-amber-500 to-amber-600', value: promptCount,
      path: '/prompts', show: !!wsId,
    },
    {
      label: 'Tools', desc: 'Functions, MCP & webhooks', icon: WrenchIcon,
      color: 'from-rose-500 to-rose-600', value: toolCount,
      path: '/tools', show: !!wsId,
    },
    {
      label: 'Secrets', desc: 'Encrypted credentials', icon: KeyIcon,
      color: 'from-cyan-500 to-cyan-600', value: wsStats?.secretCount ?? 0,
      path: '/secrets', show: !!wsId,
    },
    {
      label: 'Artifacts', desc: 'Versioned files & assets', icon: ArchiveIcon,
      color: 'from-primary-500 to-primary-600', value: artifactCount,
      path: '/artifacts', show: !!wsId,
    },
  ].filter((c) => c.show)

  // Usage cards show the SELECTED workspace's numbers, not the sum
  // across all own workspaces: the rest of this page (resource cards,
  // recent runs, activity pulse) is per-workspace, so global totals
  // read as a contradiction - 0 calls next to runs with tokens. The
  // cards link to /telemetry and /budget, which are single-workspace
  // scoped, so the numbers they show are the workspace block's only:
  // when there is no workspace block there is nothing to show, and
  // the cards read 0 instead of a global total that belongs to no
  // page the links open.
  const usageScope = wsId ? 'in this workspace' : 'across your workspaces'
  const usageCalls = wsStats?.callCount ?? 0
  // Failed provider attempts are not successful calls (their rows
  // carry estimated tokens for a call that never happened), so they
  // stay out of the headline totals - but they are labelled here
  // instead of silently dropped, so a failed run is visible in usage
  // instead of reading as a clean 0 next to failed runs.
  const usageFailedCalls = wsStats?.failedCallCount ?? 0
  const usageTokens = wsStats?.totalTokens ?? 0
  const usageCost = wsStats?.totalCost ?? 0
  const platformCards = [
    {
      label: 'LLM Calls', icon: ActivityIcon, color: 'text-sky-400',
      value: usageCalls,
      sub: `in the last ${DASHBOARD_WINDOW_DAYS} days · ${usageScope}${usageFailedCalls > 0 ? ` · ${usageFailedCalls} failed call${usageFailedCalls === 1 ? '' : 's'}` : ''}`,
      path: '/telemetry',
    },
    {
      label: 'Tokens Processed', icon: CpuIcon, color: 'text-amber-400',
      value: usageTokens, sub: `${DASHBOARD_WINDOW_DAYS}-day total · ${usageScope}`, path: '/telemetry',
    },
    {
      label: 'Configured Providers', icon: GlobeIcon, color: 'text-emerald-400',
      value: stats.configuredProviders, sub: `${stats.modelCount} models available`, path: '/providers',
    },
    {
      label: 'Total Spend', icon: DollarSignIcon, color: 'text-rose-400',
      value: usageCost > 0 ? `$${usageCost.toFixed(6)}` : '$0', sub: `${DASHBOARD_WINDOW_DAYS}-day total · ${usageScope}`, path: '/budget',
    },
  ]

  const firstName = user?.fullName ? user.fullName.split(' ')[0] : ''

  return (
    <div className="space-y-8">
      {/* ── One-time welcome - only right after a fresh login ─────── */}
      {isAuthenticated && showWelcome && (
        <motion.div
          className="relative overflow-hidden rounded-3xl border border-primary-500/20 bg-gradient-to-br from-primary-500/[0.12] via-surface-900/60 to-transparent p-6 sm:p-8"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
        >
          <motion.div
            className="absolute -top-24 -right-16 w-72 h-72 rounded-full bg-primary-500/15 blur-3xl pointer-events-none"
            animate={{ scale: [1, 1.1, 1], opacity: [0.5, 0.8, 0.5] }}
            transition={{ duration: 5, repeat: Infinity, ease: 'easeInOut' }}
            aria-hidden
          />
          <div className="relative flex flex-col sm:flex-row sm:items-center gap-6">
            <div className="flex items-center gap-4 min-w-0 flex-1">
              <motion.div
                className="flex items-center justify-center flex-shrink-0"
                initial={{ scale: 0.8, rotate: -6 }}
                animate={{ scale: 1, rotate: 0 }}
                transition={{ delay: 0.1, type: 'spring', stiffness: 260, damping: 18 }}
              >
                <LogoIcon size={52} />
              </motion.div>
              <div className="min-w-0">
                <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-surface-100">
                  Welcome back{firstName ? `, ${firstName}` : ''}
                </h1>
                <p className="text-surface-400 mt-1 text-sm">
                  {workspaceTotal > 0
                    ? `You have ${workspaceTotal} workspace${workspaceTotal !== 1 ? 's' : ''} and ${stats.configuredProviders} provider${stats.configuredProviders !== 1 ? 's' : ''} ready. Pick up where you left off.`
                    : 'Let\'s set up your studio - it takes about a minute.'}
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2 flex-shrink-0">
              {stats.workspaceCount > 0 ? (
                <Link
                  to={`/workspaces/${stats.firstWs}`}
                  className="btn-primary inline-flex items-center gap-2"
                >
                  Open workspace
                  <ArrowRightIcon size={15} />
                </Link>
              ) : (
                <button onClick={() => seedDemo()} disabled={seeding} className="btn-primary inline-flex items-center gap-2">
                  {seeding ? (
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  ) : (
                    <RocketIcon size={15} />
                  )}
                  {seeding ? 'Loading…' : 'Load demo workspace'}
                </button>
              )}
            </div>
          </div>
        </motion.div>
      )}

      {/* ── Guest hero - marketing surface, shown to visitors ─────── */}
      {/* Local mode has no sign-in: the local user is always signed in, so
          the "Sign in to save your work" / "Create an account" CTAs never
          render here. */}
      {!isGuest && !isAuthenticated && !isLocalMode() && (
        <motion.div
          className="relative overflow-hidden rounded-3xl border border-white/[0.06] bg-gradient-to-br from-white/[0.04] to-transparent p-6 sm:p-10"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
        >
          <motion.div
            className="absolute -top-24 -right-16 w-72 h-72 rounded-full bg-primary-500/10 blur-3xl pointer-events-none"
            animate={{ scale: [1, 1.1, 1], opacity: [0.5, 0.8, 0.5] }}
            transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut' }}
            aria-hidden
          />
          <motion.div
            className="absolute -bottom-32 -left-20 w-96 h-96 rounded-full bg-info/10 blur-3xl pointer-events-none"
            animate={{ scale: [1, 1.15, 1], opacity: [0.4, 0.7, 0.4] }}
            transition={{ duration: 5, repeat: Infinity, ease: 'easeInOut', delay: 1 }}
            aria-hidden
          />
          <div className="relative flex flex-col lg:flex-row lg:items-center gap-8">
            <div className="flex-1 min-w-0">
              <motion.div className="flex items-center gap-3 mb-4" initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.2, duration: 0.4 }}>
                <motion.div
                  className="flex items-center justify-center flex-shrink-0"
                  whileHover={{ scale: 1.05, rotate: 5 }}
                  transition={{ type: 'spring', stiffness: 300, damping: 20 }}
                >
                  <LogoIcon size={44} />
                </motion.div>
                <p className="microlabel">agent orchestration studio</p>
              </motion.div>
              <motion.h1 className="text-3xl sm:text-5xl font-semibold tracking-tight leading-[1.05]" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3, duration: 0.5 }}>
                Build agents that <span className="text-gradient-animated">work while you sleep</span>.
              </motion.h1>
              <motion.p className="text-surface-400 mt-3 text-sm sm:text-base max-w-xl" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.5 }}>
                Orchestrate AI agents, workflows, tools & memory in isolated workspaces.
                Explore everything. Nothing is hidden; your data waits for you.
              </motion.p>
              <motion.div className="flex flex-wrap items-center gap-3 mt-6" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.6 }}>
                <Link to="/login" className="btn-primary inline-flex items-center gap-2">
                  <LogInIcon size={16} />
                  Sign in to save your work
                </Link>
                <Link to="/register" className="btn-secondary inline-flex items-center gap-2">
                  <RocketIcon size={16} />
                  Create an account
                </Link>
              </motion.div>
            </div>
            <motion.div className="hidden lg:block glass-panel p-5 w-72 flex-shrink-0" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.4, duration: 0.5 }}>
              <p className="microlabel mb-4">how it works</p>
              <div className="space-y-0">
                {PIPELINE.map((step, i) => (
                  <motion.div key={step.label} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.5 + i * 0.1 }}>
                    <div className="flex items-center gap-3 py-1.5">
                      <div className="w-9 h-9 rounded-xl bg-surface-800/80 border border-surface-700/40 flex items-center justify-center flex-shrink-0">
                        <step.icon size={16} className={step.color} />
                      </div>
                      <span className="text-sm text-surface-300">{step.label}</span>
                      {i === PIPELINE.length - 1 && <CheckIcon size={14} className="text-emerald-400 ml-auto" />}
                    </div>
                    {i < PIPELINE.length - 1 && <div className="flex justify-center"><div className="w-px h-3.5 bg-gradient-to-b from-primary-500/50 to-transparent" /></div>}
                  </motion.div>
                ))}
              </div>
            </motion.div>
          </div>
        </motion.div>
      )}

      {/* ── Empty state - no workspace yet: compact, action-first ─── */}
      {isAuthenticated && stats.workspaceCount === 0 && (
        <div className="glass-panel p-5 sm:p-6">
          <div className="flex flex-col sm:flex-row sm:items-center gap-5">
            <div className="flex items-center gap-4 min-w-0 flex-1">
              <div className="flex items-center justify-center flex-shrink-0">
                <LogoIcon size={44} />
              </div>
              <div className="min-w-0">
                <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-surface-100">
                  Set up your studio
                </h1>
                <p className="text-surface-400 mt-0.5 text-sm">
                  {isAuthenticated
                    ? 'Create a workspace to start building agents, or load a demo workspace to explore.'
                    : 'Orchestrate AI agents, workflows, tools & memory in isolated workspaces. Sign in to save your work.'}
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2 flex-shrink-0">
              {isAuthenticated ? (
                <>
                  <Link to="/workspaces?new=1" className="btn-primary inline-flex items-center gap-2">
                    <UsersIcon size={15} />
                    Create a workspace
                  </Link>
                  <button onClick={() => seedDemo()} disabled={seeding} className="btn-secondary inline-flex items-center gap-2">
                    {seeding ? (
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    ) : (
                      <RocketIcon size={15} />
                    )}
                    {seeding ? 'Loading…' : 'Load demo workspace'}
                  </button>
                </>
              ) : (
                <>
                  <Link to="/login" className="btn-primary inline-flex items-center gap-2">
                    <LogInIcon size={16} />
                    Sign in to save your work
                  </Link>
                  <Link to="/register" className="btn-secondary inline-flex items-center gap-2">
                    <RocketIcon size={16} />
                    Create an account
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ── Guest demo view - real demo workspace stats, not a hero ── */}
      {isGuest && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="microlabel mb-1.5">demo workspace · {todayLong}</p>
              <h1 className="text-2xl font-bold tracking-tight text-surface-100">Try the demo workspace</h1>
              <p className="text-surface-400 text-sm mt-0.5">
                Real agents, workflows and prompts - read-only, resets hourly. Sign up to save your own work.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={openDemoWorkspace}
                disabled={seeding}
                className="btn-primary inline-flex items-center gap-2"
              >
                {seeding ? (
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                ) : (
                  <RocketIcon size={15} />
                )}
                {seeding ? 'Loading…' : 'Open demo workspace'}
              </button>
              <Link to="/register" className="btn-secondary inline-flex items-center gap-2">
                <LogInIcon size={16} />
                Sign up to save your work
              </Link>
            </div>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            {[
              { label: 'Agents', value: agentCount, icon: BotIcon, color: 'from-emerald-500 to-emerald-600', path: '/agents' },
              { label: 'Workflows', value: workflowCount, icon: WorkflowIcon, color: 'from-primary-500 to-primary-600', path: '/workflows' },
              { label: 'Prompts', value: promptCount, icon: FileTextIcon, color: 'from-amber-500 to-amber-600', path: '/prompts' },
              { label: 'Tools', value: toolCount, icon: WrenchIcon, color: 'from-rose-500 to-rose-600', path: '/tools' },
              { label: 'Artifacts', value: artifactCount, icon: ArchiveIcon, color: 'from-primary-500 to-primary-600', path: '/artifacts' },
            ].map((card) => (
              <Link
                key={card.label}
                to={card.path}
                className="group relative rounded-2xl bg-gradient-to-b from-surface-800/60 to-surface-800/30 border border-surface-700/25 p-5 overflow-hidden transition-all duration-200 hover:border-surface-600/40 hover:-translate-y-0.5"
              >
                <div className={cn('w-10 h-10 rounded-xl bg-gradient-to-br flex items-center justify-center shadow-lg shadow-black/20 mb-4', card.color)}>
                  <card.icon size={18} className="text-white" />
                </div>
                <p className="text-2xl font-semibold tracking-tight text-surface-100 tabular-nums">{card.value.toLocaleString()}</p>
                <p className="text-sm font-medium text-surface-200 mt-1.5">{card.label}</p>
                <p className="text-xs text-surface-500 mt-0.5">in the demo workspace</p>
              </Link>
            ))}
          </div>
          {demoWorkspace?.published_agents?.length ? (
            <div className="glass-panel p-6">
              <div className="flex items-center gap-2 mb-4">
                <BotIcon size={16} className="text-primary-400" />
                <h2 className="microlabel">Chat with a demo agent</h2>
                <span className="h-px flex-1 bg-white/[0.06]" />
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {demoWorkspace.published_agents.map((agent) => (
                  <div key={agent.id} className="flex items-center gap-3 p-5 rounded-2xl bg-surface-800/50 border border-surface-700/30">
                    <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center flex-shrink-0">
                      <BotIcon size={18} className="text-emerald-400" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium text-surface-100 truncate">{agent.name}</p>
                      <p className="text-xs text-surface-500 truncate">{agent.model_provider} · {agent.model_name}</p>
                    </div>
                    <button onClick={() => setChatAgent(agent)} className="btn-primary px-3 py-1.5 text-xs">
                      Chat
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      )}
      {chatAgent && (
        <DemoChat agent={chatAgent} onClose={() => setChatAgent(null)} />
      )}

      {/* ── Returning users - compact header, straight to data ────── */}
      {isAuthenticated && !showWelcome && (
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="microlabel mb-1.5">dashboard · {todayLong}</p>
            <h1 className="text-[32px] font-extrabold tracking-tight text-surface-100">Overview</h1>
            <p className="text-surface-400 text-sm mt-0.5">
              {established ? 'Here\'s what\'s happening across your studio.' : 'Finish setting up your studio.'}
            </p>
          </div>
          {/* Workspace picker: wraps instead of stretching the page.
              With many workspaces the row was 5k px wide and pushed the
              whole dashboard sideways at phone widths. */}
          <div className="flex flex-wrap items-center gap-2">
            {stats.workspaceCount > 1 && (
              <>
                {stats.workspaces.map((ws: { id: string; name: string }) => (
                  <button
                    key={ws.id}
                    onClick={() => setSelectedWorkspace(ws.id)}
                    className={cn(
                      'px-3 py-1.5 rounded-lg text-sm transition-all',
                      (selectedWorkspaceId || stats.firstWs) === ws.id
                        ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30'
                        : 'bg-surface-800/50 text-surface-400 hover:text-surface-200 border border-surface-700/30',
                    )}
                  >
                    {ws.name}
                  </button>
                ))}
              </>
            )}
          </div>
        </div>
      )}

      {/* ── Getting Started checklist - guests & new users ───────── */}
      {showGettingStarted && (
        <div className="glass-panel p-6">
          <div className="flex items-center gap-2 mb-5">
            <SparklesIcon size={16} className="text-primary-400" />
            <h2 className="microlabel">Getting Started</h2>
            <div className="ml-auto flex items-center gap-2">
              {isAuthenticated || isLocalMode() ? (
                <span className="chip">{stepsDone}/{checklistSteps.length} complete</span>
              ) : (
                <span className="text-[11px] text-surface-500">Sign in to unlock creation</span>
              )}
              {isAuthenticated && (
                <button
                  onClick={() => seedDemo()}
                  disabled={seeding}
                  className="flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-lg bg-primary-500/10 text-primary-400 border border-primary-500/20 hover:bg-primary-500/20 transition-all duration-200 disabled:opacity-50"
                  title="Load a pre-built workspace with a support agent, workflow, prompts and tools"
                >
                  {seeding ? (
                    <div className="w-3 h-3 border-2 border-primary-500/30 border-t-primary-500 rounded-full animate-spin" />
                  ) : (
                    <RocketIcon size={13} />
                  )}
                  {seeding ? 'Loading…' : 'Load demo workspace'}
                </button>
              )}
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {checklistSteps.map((step) => (
              <Link
                key={step.key}
                to={step.path}
                className="group flex items-start gap-3 p-5 rounded-2xl bg-surface-800/50 border border-surface-700/30 hover:border-primary-500/30 hover:bg-surface-800 transition-all duration-200"
              >
                <div
                  className={cn(
                    'w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 border transition-colors duration-200',
                    step.done ? 'bg-emerald-500/10 border-emerald-500/30' : 'bg-surface-800/80 border-surface-700/40',
                  )}
                >
                  {step.done ? <CheckIcon size={18} className="text-emerald-400" /> : <step.icon size={18} className={step.color} />}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium text-surface-100 group-hover:text-primary-300 transition-colors duration-200">{step.label}</p>
                  <p className="text-xs text-surface-500 mt-0.5">{step.desc}</p>
                </div>
                <ArrowRightIcon size={15} className="text-surface-600 group-hover:text-primary-400 group-hover:translate-x-0.5 transition-all duration-200 mt-1" />
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* ── Invites for you - signed-in users only, hidden when empty ── */}
      {/* MyInvites owns the section: it fetches keys.myInvites itself
          and renders nothing when the list is empty, so the Dashboard
          needs no query of its own to gate it. */}
      {isAuthenticated && !isGuest && <MyInvites panel />}

      {/* ── Established users - premium data dashboard ────────────── */}
      {established && (
        <>
          {/* Resources */}
          <section>
            <div className="flex items-center gap-2 mb-3">
              <h2 className="microlabel">Resources</h2>
              <span className="h-px flex-1 bg-white/[0.06]" />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {resourceCards.map((card) => (
                <Link
                  key={card.label}
                  to={card.path}
                  className="card group"
                >
                  <div className="flex items-center justify-between mb-4">
                    <div className={cn('w-10 h-10 rounded-xl bg-gradient-to-br flex items-center justify-center shadow-lg shadow-black/20', card.color)}>
                      <card.icon size={18} className="text-white" />
                    </div>
                    <ArrowRightIcon size={15} className="text-surface-600 group-hover:text-primary-400 group-hover:translate-x-1 transition-all duration-200" />
                  </div>
                  <p className="text-2xl font-semibold tracking-tight text-surface-100 tabular-nums">
                    {typeof card.value === 'number' ? card.value.toLocaleString() : card.value}
                  </p>
                  <p className="text-sm font-medium text-surface-200 mt-1.5">{card.label}</p>
                  <p className="text-xs text-surface-500 mt-0.5">{card.desc}</p>
                </Link>
              ))}
            </div>
          </section>

          {/* Usage metrics - 7-day usage for the selected workspace */}
          <section>
            <div className="flex items-center gap-2 mb-3">
              <h2 className="microlabel">Usage & Providers</h2>
              <span className="h-px flex-1 bg-white/[0.06]" />
              <span className="chip">last {DASHBOARD_WINDOW_DAYS} days · {usageScope}</span>
            </div>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              {platformCards.map((card) => (
                <Link
                  key={card.label}
                  to={card.path}
                  className="card group block"
                >
                  <card.icon size={18} className={cn(card.color, 'mb-3')} />
                  <p className="text-2xl font-semibold tracking-tight text-surface-100 tabular-nums">
                    {typeof card.value === 'number' ? card.value.toLocaleString() : card.value}
                  </p>
                  <p className="text-xs text-surface-400 mt-1">{card.label}</p>
                  <p className="text-[11px] text-surface-500 mt-0.5">{card.sub}</p>
                </Link>
              ))}
            </div>
          </section>

          {/* 7-day activity pulse */}
          {wsStats && (wsStats.telemetryEvents > 0 || wsStats.telemetryErrors > 0) && (
            <section className="glass-panel p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-medium text-sm flex items-center gap-2">
                  <span className="relative flex w-2 h-2">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-40" />
                    <span className="relative inline-flex rounded-full w-2 h-2 bg-emerald-400" />
                  </span>
                  Activity pulse
                </h3>
                <Link to="/telemetry" className="text-xs text-primary-400 hover:text-primary-300 transition-colors flex items-center gap-1">
                  View telemetry <ArrowRightIcon size={11} />
                </Link>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="rounded-2xl bg-surface-800/40 border border-surface-700/25 p-5">
                  <p className="text-2xl font-bold text-surface-100 tabular-nums">{wsStats.telemetryEvents}</p>
                  <p className="text-xs text-surface-500 mt-1">Events (7d)</p>
                </div>
                <div className="rounded-2xl bg-surface-800/40 border border-surface-700/25 p-5">
                  <p className="text-2xl font-bold text-red-400 tabular-nums">{wsStats.telemetryErrors}</p>
                  <p className="text-xs text-surface-500 mt-1">Errors (7d)</p>
                </div>
                <div className="rounded-2xl bg-surface-800/40 border border-surface-700/25 p-5">
                  <p className="text-2xl font-bold text-surface-100 tabular-nums">{usageTokens.toLocaleString()}</p>
                  <p className="text-xs text-surface-500 mt-1">Tokens (7d)</p>
                </div>
                <div className="rounded-2xl bg-surface-800/40 border border-surface-700/25 p-5">
                  <p className="text-2xl font-bold text-emerald-400 tabular-nums">{usageCost > 0 ? `$${usageCost.toFixed(4)}` : '$0'}</p>
                  <p className="text-xs text-surface-500 mt-1">Spend (7d)</p>
                </div>
              </div>
            </section>
          )}

          {/* Recent runs - every run is visible with model, tokens, cost, time */}
          {wsStats && wsStats.recentRuns.length > 0 && (
            <section className="glass-panel p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-medium text-sm">Recent runs</h3>
                <Link to="/telemetry" className="text-xs text-primary-400 hover:text-primary-300 transition-colors flex items-center gap-1">
                  View telemetry <ArrowRightIcon size={11} />
                </Link>
              </div>
              <div className="space-y-2">
                {wsStats.recentRuns.map((run: { run_id: string; agent_name?: string; status?: string; model?: string; total_tokens?: number; cost_usd?: number; failed_calls?: number; created_at?: string }) => (
                  <div key={run.run_id} className="flex flex-wrap items-center gap-x-4 gap-y-1 rounded-xl bg-surface-800/40 border border-surface-700/25 px-4 py-3">
                    <span className="text-sm font-medium text-surface-100">{run.agent_name || 'Agent'}</span>
                    <span className="text-xs text-surface-400">{run.status}</span>
                    {run.model ? <span className="text-xs text-surface-400">{run.model}</span> : null}
                    <span className="text-xs text-surface-400 tabular-nums">{(run.total_tokens ?? 0).toLocaleString()} tokens</span>
                    {(run.failed_calls ?? 0) > 0 && (
                      <span className="text-xs text-red-400 tabular-nums">
                        {(run.failed_calls ?? 0)} failed call{(run.failed_calls ?? 0) === 1 ? '' : 's'}
                      </span>
                    )}
                    <span className="text-xs text-emerald-400 tabular-nums">${(run.cost_usd ?? 0).toFixed(4)}</span>
                    {run.created_at ? <span className="text-xs text-surface-500 ml-auto">{new Date(run.created_at).toLocaleString()}</span> : null}
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      )}

      {/* ── Quick Actions + All Domains - no stats needed ────────── */}
      <DashboardStaticSections isGuest={isGuest} />
    </div>
  )
}