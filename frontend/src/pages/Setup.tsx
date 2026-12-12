import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { fetchSetupStatus, runSetup } from '@/services/demo'
import { LogoIcon, RocketIcon, UsersIcon, GlobeIcon, CheckIcon } from '@/components/Icons'
import { apiErrorDetail } from '../utils/apiError'
import { keys } from '@/api/keys'

/** First-run setup: 7-step wizard (mode -> admin -> access -> providers
 * -> budgets/caps -> demo/guest -> review). One page per step with
 * back/next; each step is saved to a local draft as you go, so a refresh
 * does not lose your place. The final step submits everything in one
 * call to the setup endpoint, gated by the setup token from the server
 * startup logs (or AGENTOS_SETUP_TOKEN / AGENTOS_INIT_PASSWORD).
 * Firebase owns the account, so setup only nominates the admin email:
 * the admin is promoted on first sign-in of that email.
 */
const DRAFT_KEY = 'agentos-setup-draft'

const MODES = [
  {
    id: 'local',
    label: 'Local',
    desc: 'Single user, this machine. No login, SQLite.',
    hint: 'Needs a restart with AGENTOS_MODE=local - this choice is saved and activates on restart.',
  },
  {
    id: 'server',
    label: 'Server',
    desc: 'Multi-user, team. Accounts, signup control, admin.',
    hint: 'The safe default for anything reachable on a network.',
  },
  {
    id: 'demo',
    label: 'Demo',
    desc: 'Seeded demo workspace, guests can browse and chat.',
    hint: 'Resettable by design. Demo data never leaks into server mode.',
  },
]

const STEP_TITLES = ['Mode', 'Admin', 'Access', 'Providers', 'Budgets & caps', 'Demo & guest', 'Review']

interface Draft {
  mode: string
  adminEmail: string
  adminName: string
  guestEnabled: boolean
  demoEnabled: boolean
  registrationOpen: boolean
  galleryPublic: boolean
  defaultProvider: string
  defaultModel: string
  budgetMonthly: string
  budgetDaily: string
  chatPerMinute: string
  chatPerHour: string
  step: number
}

function loadDraft(): Partial<Draft> {
  try {
    const raw = localStorage.getItem(DRAFT_KEY)
    return raw ? (JSON.parse(raw) as Partial<Draft>) : {}
  } catch {
    return {}
  }
}

export default function Setup() {
  const { data: status, isLoading } = useQuery({
    queryKey: keys.setupStatus,
    queryFn: fetchSetupStatus,
    staleTime: 10_000,
    retry: false,
  })
  const [draft] = useState<Partial<Draft>>(loadDraft)
  const [step, setStep] = useState(draft.step ?? 0)
  const [mode, setMode] = useState(draft.mode ?? 'server')
  const [adminEmail, setAdminEmail] = useState(draft.adminEmail ?? '')
  const [adminName, setAdminName] = useState(draft.adminName ?? '')
  const [token, setToken] = useState('')
  const [guestEnabled, setGuestEnabled] = useState(draft.guestEnabled ?? true)
  const [demoEnabled, setDemoEnabled] = useState(draft.demoEnabled ?? true)
  const [registrationOpen, setRegistrationOpen] = useState(draft.registrationOpen ?? false)
  const [galleryPublic, setGalleryPublic] = useState(draft.galleryPublic ?? true)
  const [defaultProvider, setDefaultProvider] = useState(draft.defaultProvider ?? '')
  const [defaultModel, setDefaultModel] = useState(draft.defaultModel ?? '')
  const [budgetMonthly, setBudgetMonthly] = useState(draft.budgetMonthly ?? '25')
  const [budgetDaily, setBudgetDaily] = useState(draft.budgetDaily ?? '5')
  const [chatPerMinute, setChatPerMinute] = useState(draft.chatPerMinute ?? '5')
  const [chatPerHour, setChatPerHour] = useState(draft.chatPerHour ?? '20')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [done, setDone] = useState<{ admin_email: string; claimed: boolean; message: string } | null>(null)

  // Save the draft as you go: every field change persists locally (the
  // setup token is never stored). A refresh resumes at the same step.
  useEffect(() => {
    const toSave: Draft = {
      mode, adminEmail, adminName, guestEnabled, demoEnabled, registrationOpen,
      galleryPublic, defaultProvider, defaultModel, budgetMonthly, budgetDaily,
      chatPerMinute, chatPerHour, step,
    }
    try {
      localStorage.setItem(DRAFT_KEY, JSON.stringify(toSave))
    } catch { /* storage unavailable: setup still works, draft just is not kept */ }
  }, [mode, adminEmail, adminName, guestEnabled, demoEnabled, registrationOpen, galleryPublic, defaultProvider, defaultModel, budgetMonthly, budgetDaily, chatPerMinute, chatPerHour, step])

  const stepError = (): string => {
    if (step === 1) {
      if (!adminEmail.includes('@')) return 'Enter the admin email address.'
      if (!token.trim()) return 'Enter the setup token from the server startup logs (or set AGENTOS_SETUP_TOKEN).'
    }
    return ''
  }

  const next = () => {
    const err = stepError()
    if (err) {
      setError(err)
      return
    }
    setError('')
    setStep((s) => Math.min(s + 1, STEP_TITLES.length - 1))
  }
  const back = () => {
    setError('')
    setStep((s) => Math.max(s - 1, 0))
  }

  const submit = async () => {
    setError('')
    const err = stepError()
    if (err) {
      setError(err)
      setStep(1)
      return
    }
    setSaving(true)
    try {
      const res = await runSetup({
        admin_email: adminEmail,
        admin_name: adminName || undefined,
        mode,
        setup_token: token.trim(),
        settings: {
          guest_enabled: guestEnabled,
          demo_enabled: demoEnabled,
          registration_open: registrationOpen,
          gallery_public: galleryPublic,
          ...(defaultProvider ? { default_provider: defaultProvider } : {}),
          ...(defaultModel ? { default_model: defaultModel } : {}),
          demo_budget_monthly_usd: Number(budgetMonthly) || 25,
          demo_budget_daily_usd: Number(budgetDaily) || 5,
          guest_chat_per_minute: Number(chatPerMinute) || 5,
          guest_chat_per_hour: Number(chatPerHour) || 20,
        },
      })
      try {
        localStorage.removeItem(DRAFT_KEY)
      } catch { /* ignore */ }
      setDone(res)
    } catch (err: unknown) {
      setError(apiErrorDetail(err) || 'Setup failed. Check the token and try again.')
    } finally {
      setSaving(false)
    }
  }

  if (isLoading) {
    // A lone spinner on the near-black background read as a black screen;
    // label it so the wait is legible.
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-4 bg-surface-950">
        <LogoIcon size={72} />
        <div className="flex items-center gap-3 text-surface-400">
          <div className="w-5 h-5 border-2 border-primary-500 border-t-transparent rounded-full animate-spin" />
          <span className="text-sm">Loading setup…</span>
        </div>
      </div>
    )
  }

  if (!status?.setup_available) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-surface-950 p-4">
        <div className="glass-panel p-8 max-w-md text-center">
          <LogoIcon size={72} className="mx-auto mb-4" />
          <h1 className="text-xl font-semibold">Setup is already complete</h1>
          <p className="text-surface-400 text-sm mt-2">
            This instance already has an admin. Change deployment settings in the Admin UI instead.
          </p>
          <Link to="/dashboard" className="btn-primary inline-flex mt-6">Go to dashboard</Link>
        </div>
      </div>
    )
  }

  if (done) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-surface-950 p-4">
        <div className="glass-panel p-8 max-w-md text-center">
          <CheckIcon size={32} className="mx-auto mb-4 text-emerald-400" />
          <h1 className="text-xl font-semibold">Setup complete</h1>
          <p className="text-surface-400 text-sm mt-2">{done.message}</p>
          {!done.claimed && (
            <p className="text-surface-400 text-sm mt-2">
              Sign in with <span className="text-surface-200 font-medium">{done.admin_email}</span> to claim admin.
            </p>
          )}
          <Link to="/login" className="btn-primary inline-flex mt-6">Sign in</Link>
        </div>
      </div>
    )
  }

  const toggle = (value: boolean, set: (v: boolean) => void) => (
    <button
      type="button"
      role="switch"
      aria-checked={value}
      onClick={() => set(!value)}
      className={`w-10 h-6 rounded-full transition-colors flex-shrink-0 ${value ? 'bg-primary-500' : 'bg-surface-700'}`}
    >
      <span className={`block w-5 h-5 rounded-full bg-white shadow transition-transform mt-0.5 ${value ? 'translate-x-[18px]' : 'translate-x-0.5'}`} />
    </button>
  )

  const reviewRows: [string, string][] = [
    ['Mode', MODES.find((m) => m.id === mode)?.label || mode],
    ['Admin email', adminEmail || '-'],
    ['Admin name', adminName || '-'],
    ['Guest access', guestEnabled ? 'On' : 'Off'],
    ['Demo mode', demoEnabled ? 'On' : 'Off'],
    ['Registration open', registrationOpen ? 'Yes' : 'No'],
    ['Gallery public', galleryPublic ? 'Yes' : 'No'],
    ['Default provider', defaultProvider || '(default)'],
    ['Default model', defaultModel || '(default)'],
    ['Demo budget / month', `$${budgetMonthly}`],
    ['Demo budget / day', `$${budgetDaily}`],
    ['Guest chat / minute', chatPerMinute],
    ['Guest chat / hour', chatPerHour],
  ]

  return (
    <div className="min-h-screen bg-surface-950 py-10 px-4">
      <div className="max-w-2xl mx-auto space-y-6">
        <div className="text-center">
          <LogoIcon size={80} className="mx-auto mb-4" />
          <p className="microlabel mb-2">AgentOS Studio · first-run setup</p>
          <h1 className="text-[32px] font-extrabold tracking-tight">Set up this instance</h1>
          <p className="text-surface-400 text-sm mt-2">
            Pick how this install should behave. Everything here can be changed later in the Admin UI - nothing is
            baked in.
          </p>
        </div>

        {/* Stepper */}
        <ol className="flex items-center gap-1.5">
          {STEP_TITLES.map((title, i) => (
            <li key={title} className="flex-1">
              <button
                type="button"
                onClick={() => { if (i < step) { setError(''); setStep(i) } }}
                disabled={i > step}
                className="w-full text-left disabled:cursor-default"
                title={title}
              >
                <span className={`block h-1.5 rounded-full ${i < step ? 'bg-primary-500' : i === step ? 'bg-primary-400' : 'bg-surface-700'}`} />
                <span className={`block text-[10px] mt-1.5 truncate ${i === step ? 'text-surface-200 font-medium' : 'text-surface-500'}`}>
                  {i + 1}. {title}
                </span>
              </button>
            </li>
          ))}
        </ol>

        {status?.setup_required && (
          <div className="px-4 py-3 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-300 text-sm">
            This server is in first-admin mode: setup must finish before the app serves anything else.
          </div>
        )}
        {error && (
          <div className="px-4 py-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm">{error}</div>
        )}

        {step === 0 && (
          <section className="glass-panel p-6">
            <h2 className="font-medium flex items-center gap-2"><RocketIcon size={16} className="text-primary-400" />1 · Mode</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-4">
              {MODES.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setMode(m.id)}
                  className={`text-left rounded-xl border p-4 transition-all ${mode === m.id ? 'border-primary-500/50 bg-primary-500/10' : 'border-surface-700/40 bg-surface-800/50 hover:border-surface-600/50'}`}
                >
                  <p className="font-medium text-sm">{m.label}</p>
                  <p className="text-xs text-surface-400 mt-1">{m.desc}</p>
                  <p className="text-[11px] text-surface-500 mt-2">{m.hint}</p>
                </button>
              ))}
            </div>
          </section>
        )}

        {step === 1 && (
          <section className="glass-panel p-6">
            <h2 className="font-medium flex items-center gap-2"><UsersIcon size={16} className="text-primary-400" />2 · Admin account</h2>
            <p className="text-xs text-surface-500 mt-1">
              The admin email is nominated here; the password lives in Firebase. Sign in with this email to claim admin.
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4">
              <div>
                <label className="block text-sm font-medium text-surface-300 mb-1.5">Admin email</label>
                <input type="email" value={adminEmail} onChange={(e) => setAdminEmail(e.target.value)} placeholder="you@example.com" className="input-field" />
              </div>
              <div>
                <label className="block text-sm font-medium text-surface-300 mb-1.5">Admin name (optional)</label>
                <input type="text" value={adminName} onChange={(e) => setAdminName(e.target.value)} placeholder="Admin" className="input-field" />
              </div>
            </div>
            <div className="mt-4">
              <label className="block text-sm font-medium text-surface-300 mb-1.5">Setup token</label>
              <input
                type="password"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="From the server startup logs"
                className="input-field"
                autoComplete="off"
              />
              <p className="text-[11px] text-surface-500 mt-1.5">
                Generated on first boot and printed in the logs - or set AGENTOS_SETUP_TOKEN / AGENTOS_INIT_PASSWORD.
              </p>
            </div>
          </section>
        )}

        {step === 2 && (
          <section className="glass-panel p-6">
            <h2 className="font-medium flex items-center gap-2"><GlobeIcon size={16} className="text-primary-400" />3 · Access</h2>
            <p className="text-xs text-surface-500 mt-1">Who can get in, and what visitors can see.</p>
            <div className="space-y-4 mt-4">
              {[
                { label: 'Guest access', desc: 'Visitors can browse the demo workspace without an account', value: guestEnabled, set: setGuestEnabled },
                { label: 'Registration open', desc: 'Anyone can create an account (server mode default: closed)', value: registrationOpen, set: setRegistrationOpen },
                { label: 'Gallery public', desc: 'Published agents are visible without signing in', value: galleryPublic, set: setGalleryPublic },
              ].map((row) => (
                <div key={row.label} className="flex items-center justify-between gap-4">
                  <div>
                    <p className="text-sm font-medium">{row.label}</p>
                    <p className="text-xs text-surface-500">{row.desc}</p>
                  </div>
                  {toggle(row.value, row.set)}
                </div>
              ))}
            </div>
          </section>
        )}

        {step === 3 && (
          <section className="glass-panel p-6">
            <h2 className="font-medium">4 · Provider defaults</h2>
            <p className="text-xs text-surface-500 mt-1">Provider keys themselves are never entered here - they live in env vars or the Providers page.</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4">
              <div>
                <label className="block text-sm font-medium text-surface-300 mb-1.5">Default provider</label>
                <input type="text" value={defaultProvider} onChange={(e) => setDefaultProvider(e.target.value)} placeholder="agentrouter" className="input-field" />
              </div>
              <div>
                <label className="block text-sm font-medium text-surface-300 mb-1.5">Default model</label>
                <input type="text" value={defaultModel} onChange={(e) => setDefaultModel(e.target.value)} placeholder="deepseek-v4-flash" className="input-field" />
              </div>
            </div>
          </section>
        )}

        {step === 4 && (
          <section className="glass-panel p-6">
            <h2 className="font-medium">5 · Budgets &amp; caps</h2>
            <p className="text-xs text-surface-500 mt-1">Spend caps for the demo workspace. Leave the defaults unless you know the instance key is shared.</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4">
              <div>
                <label className="block text-sm font-medium text-surface-300 mb-1.5">Demo budget / month (USD)</label>
                <input type="number" min={0} value={budgetMonthly} onChange={(e) => setBudgetMonthly(e.target.value)} className="input-field" />
              </div>
              <div>
                <label className="block text-sm font-medium text-surface-300 mb-1.5">Demo budget / day (USD)</label>
                <input type="number" min={0} value={budgetDaily} onChange={(e) => setBudgetDaily(e.target.value)} className="input-field" />
              </div>
            </div>
          </section>
        )}

        {step === 5 && (
          <section className="glass-panel p-6">
            <h2 className="font-medium">6 · Demo &amp; guest</h2>
            <p className="text-xs text-surface-500 mt-1">What guests can do in the demo workspace, and how often.</p>
            <div className="space-y-4 mt-4">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-sm font-medium">Demo mode</p>
                  <p className="text-xs text-surface-500">Seed the demo workspace and let guests chat with demo agents</p>
                </div>
                {toggle(demoEnabled, setDemoEnabled)}
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-4">
              <div>
                <label className="block text-sm font-medium text-surface-300 mb-1.5">Guest chat / minute</label>
                <input type="number" min={1} value={chatPerMinute} onChange={(e) => setChatPerMinute(e.target.value)} className="input-field" />
              </div>
              <div>
                <label className="block text-sm font-medium text-surface-300 mb-1.5">Guest chat / hour</label>
                <input type="number" min={1} value={chatPerHour} onChange={(e) => setChatPerHour(e.target.value)} className="input-field" />
              </div>
            </div>
          </section>
        )}

        {step === 6 && (
          <section className="glass-panel p-6">
            <h2 className="font-medium flex items-center gap-2"><CheckIcon size={16} className="text-primary-400" />7 · Review &amp; finish</h2>
            <p className="text-xs text-surface-500 mt-1">Check everything, then create the instance. Use Back to change a step.</p>
            <dl className="mt-4 divide-y divide-surface-700/20">
              {reviewRows.map(([label, value]) => (
                <div key={label} className="flex items-center justify-between gap-4 py-2.5">
                  <dt className="text-sm text-surface-400">{label}</dt>
                  <dd className="text-sm font-medium text-right break-all">{value}</dd>
                </div>
              ))}
            </dl>
          </section>
        )}

        <div className="flex items-center gap-3">
          {step > 0 && (
            <button onClick={back} className="btn-secondary flex-1">Back</button>
          )}
          {step < STEP_TITLES.length - 1 ? (
            <button onClick={next} className="btn-primary flex-1">Next: {STEP_TITLES[step + 1]}</button>
          ) : (
            <button onClick={submit} disabled={saving} className="btn-primary flex-1 flex items-center justify-center gap-2">
              {saving ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <CheckIcon size={16} />}
              {saving ? 'Creating instance…' : 'Create instance'}
            </button>
          )}
        </div>
        <p className="text-center text-[11px] text-surface-600">
          Your answers are saved as a draft in this browser as you go. Nothing is sent to the server until you finish.
        </p>
      </div>
    </div>
  )
}
