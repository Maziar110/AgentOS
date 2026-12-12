import { type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { LogoIcon } from '@/components/Icons'

interface AuthLayoutProps {
  /** Eyebrow above the title, e.g. "AgentOS Studio | account recovery". */
  eyebrow: string
  title: string
  subtitle: string
  children: ReactNode
  /** Content rendered below the card (e.g. a "use a different email" link). */
  footer?: ReactNode
}

/**
 * The single shell for the auth pages (Login / Register / ForgotPassword /
 * VerifyEmail): full-screen stage, animated orbs, logo + title header, and
 * the glass card. Auth pages keep their own forms; the chrome lives here.
 * RequireAuth / ProtectedRoute wiring is untouched - this is layout only.
 */
export default function AuthLayout({ eyebrow, title, subtitle, children, footer }: AuthLayoutProps) {
  return (
    <div className="min-h-screen relative flex items-center justify-center p-4">
      <div className="stage" aria-hidden />
      <motion.div
        className="fixed top-1/4 left-1/4 w-96 h-96 rounded-full bg-primary-500/10 blur-3xl pointer-events-none"
        animate={{ scale: [1, 1.2, 1], x: [0, 30, 0], y: [0, -20, 0] }}
        transition={{ duration: 8, repeat: Infinity, ease: 'easeInOut' }}
      />
      <motion.div
        className="fixed bottom-1/4 right-1/4 w-80 h-80 rounded-full bg-info/10 blur-3xl pointer-events-none"
        animate={{ scale: [1, 1.15, 1], x: [0, -20, 0], y: [0, 30, 0] }}
        transition={{ duration: 10, repeat: Infinity, ease: 'easeInOut', delay: 2 }}
      />
      <div className="w-full max-w-md relative">
        <div className="text-center mb-8">
          <Link
            to="/"
            aria-label="AgentOS Studio - home"
            className="inline-flex items-center justify-center mb-5"
          >
            <LogoIcon size={56} />
          </Link>
          <p className="microlabel mb-3">{eyebrow}</p>
          <h1 className="text-4xl font-semibold tracking-tight text-surface-100">{title}</h1>
          <p className="text-surface-400 text-sm mt-2">{subtitle}</p>
        </div>
        <div className="glass-strong rounded-2xl p-6 space-y-4 shadow-glass">{children}</div>
        {footer}
      </div>
    </div>
  )
}

/** Full-screen "signing you in…" spinner the auth pages showed while checking redirects. */
export function AuthLoading({ message }: { message: string }) {
  return (
    <div className="min-h-screen relative flex items-center justify-center">
      <div className="stage" aria-hidden />
      <div className="text-center space-y-4">
        <div className="inline-flex items-center justify-center mx-auto">
          <LogoIcon size={56} />
        </div>
        <div className="flex items-center gap-3 text-surface-400">
          <div className="w-5 h-5 border-2 border-surface-700 border-t-primary-400 rounded-full animate-spin" />
          <span className="text-sm">{message}</span>
        </div>
      </div>
    </div>
  )
}
