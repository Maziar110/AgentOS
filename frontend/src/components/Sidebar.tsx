import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useEffect, useRef, useState } from 'react'
import { cn } from '@/utils/cn'
import { ActivityIcon, ArchiveIcon, BarChart3Icon, BotIcon, BrainIcon, ChevronLeftIcon, ChevronRightIcon, CpuIcon, DashboardIcon, FileTextIcon, GitBranchIcon, GlobeIcon, KeyIcon, LogInIcon, LogoIcon, LogOutIcon, PlayIcon, PlusIcon, ServerIcon, SettingsIcon, TrendingUpIcon, UserPlusIcon, UsersIcon, WorkflowIcon, WrenchIcon, XIcon, CheckIcon, ChevronDownIcon, WalletIcon, WebhookIcon } from '@/components/Icons'
import type { IconProps } from '@/components/Icons'
import { useAuthStore } from '@/stores/authStore'
import { useUIStore } from '@/stores/uiStore'
import { isLocalMode } from '@/utils/localMode'
import { firebaseAuth, firebaseSignOut } from '@/services/firebase'
import { CommandPaletteTrigger } from '@/components/CommandPalette'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import api, { serverLogout } from '@/services/api'
import { useWorkspaceStore } from '@/stores/workspaceStore'
import { useSelectedWorkspace, useWorkspaceListState } from '@/api/workspaces'
import { useIsGuest } from '@/utils/guest'
import { fetchSetupStatus } from '@/services/demo'
import { instanceName } from '@/utils/setupFlags'
import { keys } from '@/api/keys'
import { preloadPage } from '@/utils/preloadPage'

// ─── Navigation, grouped like industry tools (Overview / Build / …) ──

// Small media-query hook (no shared one exists yet): the sidebar is
// off-canvas below md, so this tells us when it is actually on screen.
function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(
    () =>
      typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia(query).matches,
  )
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const mql = window.matchMedia(query)
    const onChange = () => setMatches(mql.matches)
    mql.addEventListener('change', onChange)
    return () => mql.removeEventListener('change', onChange)
  }, [query])
  return matches
}

const NAV_SECTIONS: { label: string; items: { label: string; path: string; icon: React.FC<IconProps>; signedInOnly?: boolean; advanced?: boolean; superuserOnly?: boolean }[] }[] = [
  {
    label: 'Overview',
    items: [
      { label: 'Dashboard', path: '/dashboard', icon: DashboardIcon },
      { label: 'Invites', path: '/invites', icon: UserPlusIcon },
      { label: 'Gallery', path: '/gallery', icon: GlobeIcon },
    ],
  },
  {
    label: 'Build',
    items: [
      { label: 'Agents', path: '/agents', icon: BotIcon },
      { label: 'Teams', path: '/teams', icon: UsersIcon },
      { label: 'Orchestrators', path: '/orchestrators', icon: GitBranchIcon },
      { label: 'Workflows', path: '/workflows', icon: WorkflowIcon },
      { label: 'Prompts', path: '/prompts', icon: FileTextIcon },
      { label: 'Tools', path: '/tools', icon: WrenchIcon },
      { label: 'MCP', path: '/mcp', icon: CpuIcon },
    ],
  },
  {
    label: 'Data',
    items: [
      { label: 'Memory', path: '/memory', icon: BrainIcon },
      { label: 'Artifacts', path: '/artifacts', icon: ArchiveIcon },
      { label: 'Graphs', path: '/graphs', icon: GitBranchIcon, advanced: true },
      { label: 'Telemetry', path: '/telemetry', icon: ActivityIcon },
    ],
  },
  {
    label: 'Test & Ship',
    items: [
      { label: 'Playground', path: '/playground', icon: PlayIcon },
      // Sign-in-only pages: guests would only bounce to login after the
      // click, so the entries stay hidden for them instead.
      { label: 'Evaluations', path: '/evaluations', icon: BarChart3Icon, signedInOnly: true, advanced: true },
      { label: 'A/B Testing', path: '/ab-testing', icon: TrendingUpIcon, signedInOnly: true, advanced: true },
      { label: 'Infrastructure', path: '/iac', icon: ServerIcon, signedInOnly: true, advanced: true },
      { label: 'Webhook Debugger', path: '/webhook-debugger', icon: WebhookIcon, signedInOnly: true, advanced: true },
      { label: 'Budget', path: '/budget', icon: WalletIcon, signedInOnly: true },
    ],
  },
  {
    // Profile and API Keys moved into the one Settings page (tabs);
    // Admin has its own sidebar entry below. Providers and Secrets
    // stay here: they are their own surfaces, not settings sections.
    // Keys & Secrets is the map that says which kind goes where.
    label: 'Access',
    items: [
      { label: 'Keys & Secrets', path: '/keys', icon: KeyIcon, signedInOnly: true },
      { label: 'Providers', path: '/providers', icon: GlobeIcon, signedInOnly: true },
      { label: 'Secrets', path: '/secrets', icon: KeyIcon, signedInOnly: true },
    ],
  },
  {
    // Deployment config is not user settings: it lives on its own
    // page, and only superusers ever see the entry.
    label: 'Admin',
    items: [
      { label: 'Admin', path: '/admin', icon: ServerIcon, signedInOnly: true, superuserOnly: true },
    ],
  },
]

// Workspace switcher embedded in the sidebar (collapsed → chevron only)
function SidebarWorkspaceSwitcher({ collapsed }: { collapsed: boolean }) {
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const { id: selectedWorkspaceId, name: selectedWorkspaceName } = useSelectedWorkspace()
  const { setSelectedWorkspace } = useWorkspaceStore()
  const isGuest = useIsGuest()
  // One list for every switcher: the user's own workspaces, plus the
  // public demo workspace merged in for guests only. The name above is
  // derived from the same list, not stored (T23 F3).
  const { list, isLoading, isError, refetch } = useWorkspaceListState()

  // Escape closes the dropdown: same missing key handler as the top-bar
  // switcher - once open it only closed by picking a workspace.
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open])

  // A failed or still-loading workspace list used to hide this whole
  // switcher (list.length === 0 returned null), so a backend outage
  // took the "Personal" switcher and its initial tile out of the
  // sidebar with it. The switcher stays now: with no list it shows
  // the last-known workspace name from the store and its dropdown
  // stays shut, instead of vanishing.
  const listEmpty = list.length === 0
  // With no selection at all the switcher still renders: a loading
  // state while the list is in flight, a retry state once it has
  // failed. Returning null here used to drop the switcher out of the
  // sidebar entirely on a fresh sign-in, so the header had no
  // workspace control at all.
  if (listEmpty && !selectedWorkspaceId) {
    return (
      <div className={cn('relative px-2', !collapsed && 'flex items-center gap-1')}>
        <button
          onClick={() => { if (isError) refetch() }}
          disabled={!isError}
          className={cn(
            'flex items-center gap-2.5 px-3 h-9 rounded-xl text-sm transition-all duration-200',
            'bg-surface-900/60 border border-surface-700/30 hover:border-surface-600/60 text-surface-200',
            collapsed ? 'w-full justify-center px-1' : 'flex-1 min-w-0',
          )}
          title={isLoading ? 'Loading workspaces…' : isError ? 'Workspace list failed to load - click to retry' : 'You have no workspaces yet'}
        >
          <span className={cn(
            'flex items-center justify-center w-5 h-5 rounded-md text-[10px] font-bold flex-shrink-0',
            'bg-primary-500/15 text-primary-400 border border-primary-500/25',
          )}>
            {isLoading ? '…' : isError ? '!' : 'W'}
          </span>
          {!collapsed && (
            <span className="flex-1 text-left truncate text-[13px]">
              {isLoading ? 'Loading workspaces…' : isError ? 'Workspaces unavailable - retry' : 'No workspaces yet'}
            </span>
          )}
        </button>
      </div>
    )
  }

  // Switching workspace stays on the same page: every page reads the
  // selected workspace from the store and refetches under it, so
  // navigating away just loses the user's place. Only a
  // workspace-scoped URL carries the old workspace id, so only that
  // needs rewriting to the new one.
  const handleSelect = (ws: { id: string; name: string }) => {
    setSelectedWorkspace(ws.id, isGuest ? 'guest' : 'signed-in', ws.name)
    setOpen(false)
    const scoped = location.pathname.match(/^\/workspaces\/[^/]+(\/.*)?$/)
    if (scoped) {
      navigate(`/workspaces/${ws.id}${scoped[1] ?? ''}`)
    }
  }

  return (
    <div className={cn('relative px-2', !collapsed && 'flex items-center gap-1')}>
      <button
        onClick={() => setOpen(!open)}
        disabled={listEmpty}
        className={cn(
          'flex items-center gap-2.5 px-3 h-9 rounded-xl text-sm transition-all duration-200',
          'bg-surface-900/60 border border-surface-700/30 hover:border-surface-600/60 text-surface-200',
          collapsed ? 'w-full justify-center px-1' : 'flex-1 min-w-0',
        )}
        title={listEmpty ? 'Workspace list unavailable right now' : selectedWorkspaceName || 'Select workspace'}
      >
        <span className={cn(
          'flex items-center justify-center w-5 h-5 rounded-md text-[10px] font-bold flex-shrink-0',
          'bg-primary-500/15 text-primary-400 border border-primary-500/25',
        )}>
          {(selectedWorkspaceName || 'W').slice(0, 1).toUpperCase()}
        </span>
        {!collapsed && (
          <>
            <span className="flex-1 text-left truncate text-[13px]">
              {selectedWorkspaceName || 'Select workspace'}
            </span>
            <ChevronDownIcon size={13} className="text-surface-500 flex-shrink-0" />
          </>
        )}
      </button>

      {/* Workspace members & details: opens the current workspace's
          management page (members, invites, rename). Hidden when
          collapsed (no room) - the top-bar selector carries the same
          gear. The demo workspace stays read-only there; its
          management actions already 403. */}
      {!collapsed && selectedWorkspaceId && (
        <button
          onClick={() => navigate(`/workspaces/${selectedWorkspaceId}`)}
          className="w-9 h-9 flex-shrink-0 flex items-center justify-center rounded-xl bg-surface-900/60 border border-surface-700/30 hover:border-surface-600/60 text-surface-400 hover:text-surface-200 transition-all duration-200"
          title="Workspace members & details"
          aria-label="Workspace members & details"
        >
          <SettingsIcon size={16} />
        </button>
      )}

      {open && !listEmpty && (
        <>
          <div className="fixed inset-0 z-10" onClick={() => setOpen(false)} />
          <div className="absolute left-2 right-2 top-full mt-1 z-20 solid-panel p-1 shadow-xl max-h-60 overflow-y-auto">
            {list.map((ws) => (
              <button
                key={ws.id}
                onClick={() => handleSelect(ws)}
                className={cn(
                  'w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-all duration-150',
                  selectedWorkspaceId === ws.id
                    ? 'bg-primary-500/10 text-primary-400'
                    : 'text-surface-300 hover:bg-surface-800',
                )}
              >
                <span className="flex-1 text-left truncate">{ws.name}</span>
                {ws.is_demo && <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex-shrink-0">demo</span>}
                {selectedWorkspaceId === ws.id && <CheckIcon size={13} className="flex-shrink-0" />}
              </button>
            ))}
            <div className="border-t border-surface-700/50 mt-1 pt-1">
              {/* Guests see demo only: no workspace creation anywhere. */}
              {!isGuest && (
                <button
                  onClick={() => {
                    setOpen(false)
                    // ?new=1 opens the same CreateModal the /workspaces
                    // page uses, instead of landing on the list first.
                    navigate('/workspaces?new=1')
                  }}
                  className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-surface-300 hover:bg-surface-800 transition-all duration-150"
                >
                  <PlusIcon size={14} className="flex-shrink-0" />
                  <span className="flex-1 text-left">New workspace</span>
                </button>
              )}
              <button
                onClick={() => {
                  setOpen(false)
                  navigate('/workspaces')
                }}
                className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-surface-300 hover:bg-surface-800 transition-all duration-150"
              >
                <span className="flex-1 text-left">View all workspaces</span>
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  )
}

export default function Sidebar() {
  const { sidebarCollapsed: collapsed, toggleSidebar, mobileSidebarOpen, setMobileSidebarOpen } = useUIStore()
  const clearAuth = useAuthStore((s) => s.clearAuth)
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)
  const user = useAuthStore((s) => s.user)
  const clearSelectedWorkspace = useWorkspaceStore((s) => s.clearSelectedWorkspace)
  const queryClient = useQueryClient()
  // Instance brand from setup status (name + tagline from Admin Settings).
  const { data: setupStatus } = useQuery({
    queryKey: keys.setupStatus,
    queryFn: fetchSetupStatus,
    staleTime: 10 * 60_000,
    retry: false,
  })
  const brand = instanceName(setupStatus)
  const tagline = (setupStatus?.instance_tagline || '').trim()
  const location = useLocation()
  const navigate = useNavigate()
  // Sign-in-only entries stay hidden for guests: a dead click that only
  // bounces to login is worse than a missing entry.
  const isGuest = useIsGuest()
  const visibleSections = NAV_SECTIONS.map((section) => ({
    ...section,
    items: section.items.filter(
      (item) => (!item.signedInOnly || !isGuest) && (!item.superuserOnly || user?.isSuperuser),
    ),
  })).filter((section) => section.items.length > 0)

  // Advanced pages (Evaluations, A/B Testing, Infrastructure, Webhook
  // Debugger, Graphs) hide under one "More" group until the workspace
  // has its first agent: five expert pages on day one is noise. The
  // agents list shares its query key with the Agents page, so this is
  // a cache hit once that page has loaded.
  const { id: selectedWorkspaceId } = useSelectedWorkspace()
  const { data: agentsData } = useQuery({
    queryKey: keys.agents(selectedWorkspaceId),
    queryFn: () => api.get(`/workspaces/${selectedWorkspaceId}/agents/`).then((r) => r.data),
    enabled: !!selectedWorkspaceId,
  })
  const hasAgents = Array.isArray(agentsData) && agentsData.length > 0
  const [moreOpen, setMoreOpen] = useState(false)
  const shownSections = visibleSections.map((section) => ({
    ...section,
    items: section.items.filter((item) => hasAgents || !item.advanced),
  })).filter((section) => section.items.length > 0)
  const moreItems = hasAgents
    ? []
    : visibleSections.flatMap((section) => section.items.filter((item) => item.advanced))

  // Active-state matching that understands both URL forms of a page:
  // the global route (/agents) and the workspace-scoped twin
  // (/workspaces/:id/agents) that Workspace detail cards link to.
  // A detail page counts as its section too (/agents/:id is still
  // Agents), so opening a record never leaves the sidebar blank or
  // lights up a neighbour entry. Workflow pages have no sidebar entry
  // by design, so they highlight nothing.
  const isNavItemActive = (itemPath: string, pathname: string) => {
    // The dashboard lives at both / and /dashboard (the logo links
    // home to /): / lights up Dashboard and nothing else, so coming
    // home never leaves the previous page highlighted.
    if (itemPath === '/dashboard' && pathname === '/') return true
    // Segment-boundary prefix match: /agents matches /agents/:id but
    // never /agents-foo.
    const under = (path: string) => path === itemPath || path.startsWith(`${itemPath}/`)
    if (under(pathname)) return true
    const scoped = pathname.match(/^\/workspaces\/[^/]+(?:\/(.+))?$/)
    if (!scoped) return false
    return under(`/${scoped[1] || ''}`)
  }

  const renderNavItem = (item: { label: string; path: string; icon: React.FC<IconProps> }) => {
    const active = isNavItemActive(item.path, location.pathname)
    return (
      <NavLink
        key={item.path}
        to={item.path}
        onMouseEnter={() => preloadPage(item.path)}
        onFocus={() => preloadPage(item.path)}
        aria-current={active ? 'page' : undefined}
        aria-label={item.label}
        title={item.label}
        className={cn(
          // Fixed row height: expanded rows measure the 13px label
          // (~19.5px line) and collapsed rows only the 18px icon, so
          // without h-9 every row is ~1.5px shorter collapsed and the
          // whole stack drifts up on collapse. Icon-only links also
          // get a name + hover tooltip, so aiming at one icon can
          // never silently land on its neighbour.
          'group relative flex items-center gap-3 px-3 py-2 h-9 rounded-xl text-[13px] font-medium transition-all duration-200',
          active
            ? 'nav-active'
            : 'text-surface-400 hover:text-surface-100 hover:bg-surface-800/60 active:scale-[0.98]',
          collapsed && 'justify-center px-2',
        )}
      >
        <>
          {/* Active accent bar */}
          {active && !collapsed && (
            <span className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-5 rounded-full bg-primary-500" />
          )}
          <item.icon
            className="w-[18px] h-[18px] flex-shrink-0 transition-colors"
            size={18}
          />
          {!collapsed && <span className="truncate">{item.label}</span>}
        </>
      </NavLink>
    )
  }

  const handleSignOut = async () => {
    await serverLogout()
    try { await firebaseSignOut(firebaseAuth) } catch { /* ignore */ }
    clearAuth()
    clearSelectedWorkspace()
    // Drop every cached server response so the next account can't see the
    // previous user's data flash on screen before refetching.
    queryClient.clear()
    localStorage.removeItem('agentos-auth')
    localStorage.removeItem('agentos-workspace')
    navigate('/')
  }

  useEffect(() => {
    setMobileSidebarOpen(false)
  }, [location.pathname, setMobileSidebarOpen])

  // Bug 17: in a short window the entries below the fold are only
  // reachable by scrolling the sidebar, and the active entry can sit
  // below the fold unseen. Bring it into view on every navigation so
  // the current page is always visible without a manual scroll.
  const navRef = useRef<HTMLElement | null>(null)
  useEffect(() => {
    navRef.current
      ?.querySelector('.nav-active')
      ?.scrollIntoView({ block: 'nearest' })
  }, [location.pathname])

  useEffect(() => {
    if (mobileSidebarOpen) {
      document.body.style.overflow = 'hidden'
    } else {
      document.body.style.overflow = ''
    }
    return () => { document.body.style.overflow = '' }
  }, [mobileSidebarOpen])

  // Below md the closed sidebar is translated off-canvas but stays in
  // the accessibility tree, so screen readers see every nav link twice
  // (once in the sidebar, once in the visible page). Hide it from the
  // tree while it is off screen; on md and up it is always visible.
  const isMobile = useMediaQuery('(max-width: 767px)')
  const sidebarHidden = isMobile && !mobileSidebarOpen

  return (
    <>
      {mobileSidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/50 backdrop-blur-sm md:hidden"
          onClick={() => setMobileSidebarOpen(false)}
        />
      )}

      <aside
        aria-hidden={sidebarHidden || undefined}
        inert={sidebarHidden || undefined}
        className={cn(
          'fixed left-0 top-0 h-full z-40 flex flex-col',
          'app-sidebar border-r border-surface-700/30',
          // Native-app feel: a spring-like curve instead of linear ease
          'transition-[width,transform] duration-300 ease-[cubic-bezier(0.32,0.72,0,1)]',
          'md:translate-x-0',
          mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full',
          // Width comes from --sidebar-width on the layout root, the
          // same variable the main margin reads. Never hardcode it here.
          'w-[var(--sidebar-width)]',
        )}
      >
        {/* Logo - links home (dashboard for signed-in users, guest
            dashboard for guests; both render on "/"). */}
        <Link
          to="/"
          aria-label="AgentOS Studio - home"
          className={cn('flex items-center h-16 border-b border-white/[0.05] flex-shrink-0', collapsed ? 'justify-center' : 'px-5')}
        >
          <div className="flex items-center gap-3 min-w-0">
            <LogoIcon size={42} />
            {!collapsed && (
              <div className="min-w-0 leading-tight">
                {brand === 'AgentOS Studio' ? (
                  <>
                    <span className="text-sm font-semibold tracking-tight text-surface-100">
                      Agent<span className="text-primary-400">OS</span>
                    </span>
                    <span className="microlabel block mt-0.5">
                      {tagline || 'studio'}
                    </span>
                  </>
                ) : (
                  <>
                    <span className="text-sm font-semibold tracking-tight text-surface-100 truncate block">
                      {brand}
                    </span>
                    <span className="microlabel block mt-0.5 truncate">
                      {tagline || 'studio'}
                    </span>
                  </>
                )}
              </div>
            )}
          </div>
        </Link>

        {/* Search / Cmd+K - fixed height (12px top padding + 38px
            trigger) in both states: the trigger unmounts when
            collapsed, and without the fixed height the whole nav
            below it jumped up ~38px on every collapse. */}
        <div className={cn('pt-3 flex-shrink-0 h-[50px]', collapsed ? 'px-2' : 'px-3')}>
          {!collapsed && <CommandPaletteTrigger />}
        </div>

        {/* Workspace switcher */}
        <div className={cn('mt-2 flex-shrink-0', collapsed && 'px-2')}>
          <SidebarWorkspaceSwitcher collapsed={collapsed} />
        </div>

        {/* Navigation */}
        <nav ref={navRef} className="flex-1 overflow-y-auto py-3 px-2 space-y-4">
          {shownSections.map((section) => (
            <div key={section.label}>
              {/* Label stays in the DOM when collapsed, just
                  invisible: unmounting it dropped ~22px per section,
                  so every nav item below shifted up on collapse and
                  clicks landed on the wrong row. */}
              <p className={cn('microlabel px-3 mb-1.5', collapsed && 'invisible')}>
                {section.label}
              </p>
              <div className="space-y-0.5">
                {section.items.map((item) => renderNavItem(item))}
              </div>
            </div>
          ))}
          {moreItems.length > 0 && (
            <div>
              <p className={cn('microlabel px-3 mb-1.5', collapsed && 'invisible')}>
                More
              </p>
              <div className="space-y-0.5">
                <button
                  onClick={() => setMoreOpen(!moreOpen)}
                  aria-expanded={moreOpen}
                  aria-label="More"
                  title="More"
                  className={cn(
                    'w-full flex items-center gap-3 px-3 py-2 h-9 rounded-xl text-[13px] font-medium transition-all duration-200',
                    'text-surface-400 hover:text-surface-100 hover:bg-surface-800/60 active:scale-[0.98]',
                    collapsed && 'justify-center px-2',
                  )}
                >
                  <ChevronDownIcon
                    size={18}
                    className={cn('w-[18px] h-[18px] flex-shrink-0 transition-transform', moreOpen && 'rotate-180')}
                  />
                  {!collapsed && <span className="truncate">More</span>}
                </button>
                {moreOpen && moreItems.map((item) => renderNavItem(item))}
              </div>
            </div>
          )}
        </nav>

        {/* Footer */}
        <div className={cn('border-t border-surface-700/30 py-3 flex-shrink-0', collapsed ? 'px-2' : 'px-3')}>
          {/* Local mode: the local user is always signed in, so the guest
              "Sign in to save your work" card and the Sign in / Create
              account buttons never render. There is also nothing to sign
              out of, so the Sign out button is hidden too - Settings stays. */}
          {isAuthenticated || isLocalMode() ? (
            <>
              <button
                onClick={() => navigate('/settings')}
                className={cn(
                  'w-full flex items-center gap-3 px-3 py-2 rounded-xl text-[13px] font-medium transition-all duration-200 mb-1',
                  'text-surface-400 hover:text-surface-200 hover:bg-surface-800/50',
                  collapsed && 'justify-center px-2',
                )}
              >
                <SettingsIcon size={18} />
                {!collapsed && <span>Settings</span>}
              </button>


              {!isLocalMode() && (
                <button
                  onClick={handleSignOut}
                  className={cn(
                    'w-full flex items-center gap-3 px-3 py-2 rounded-xl text-[13px] font-medium transition-all duration-200',
                    'text-surface-400 hover:text-red-400 hover:bg-red-500/10',
                    collapsed && 'justify-center px-2',
                  )}
                >
                  <LogOutIcon size={18} />
                  {!collapsed && <span>Sign out</span>}
                </button>
              )}
            </>
          ) : (
            <div className={cn('space-y-1.5', collapsed && 'flex flex-col items-center')}>
              {!collapsed && (
                <div className="px-3 py-2.5 rounded-xl bg-primary-500/5 border border-primary-500/15">
                  <p className="text-xs font-semibold text-primary-400">Guest mode</p>
                  <p className="text-[11px] text-surface-500 mt-0.5 leading-snug">
                    Explore freely. Sign in to save your work.
                  </p>
                </div>
              )}
              <Link
                to="/login"
                className="btn-primary w-full flex items-center justify-center gap-2"
              >
                <LogInIcon size={16} />
                {!collapsed && <span>Sign in</span>}
              </Link>
              <Link
                to="/register"
                className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-[13px] font-medium bg-surface-800/60 hover:bg-surface-800 border border-surface-700/40 text-surface-200 transition-all duration-200"
              >
                <UserPlusIcon size={16} />
                {!collapsed && <span>Create account</span>}
              </Link>
            </div>
          )}

          <button
            onClick={toggleSidebar}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="hidden md:flex w-full items-center justify-center gap-2 px-3 py-2 rounded-xl text-surface-500 hover:text-surface-300 hover:bg-surface-800/50 transition-all duration-200 text-[13px] active:scale-[0.97]"
          >
            {collapsed ? <ChevronRightIcon size={16} /> : <><ChevronLeftIcon size={16} /> Collapse</>}
          </button>
          <button
            onClick={() => setMobileSidebarOpen(false)}
            className="flex md:hidden w-full items-center justify-center gap-2 px-3 py-2 rounded-xl text-surface-500 hover:text-surface-300 hover:bg-surface-800/50 transition-all duration-200 text-[13px]"
          >
            <XIcon size={16} /> Close
          </button>
        </div>
      </aside>
    </>
  )
}

