import { type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { LogoIcon } from '@/components/Icons'

interface AuthCardProps {
  /** Small functional heading inside the card (e.g. the 2FA step). The
      sign-in form itself has no heading: logo + fields only. */
  title?: string
  /** One line of functional helper text under the title, if the step needs it. */
  subtitle?: string
  children: ReactNode
  /** Content rendered below the card. */
  footer?: ReactNode
}

/**
 * Minimal centered card for the auth pages: logo + compact card, no
 * eyebrow, no big title, no decorative copy. Login uses it; the legal
 * pages (Terms / Privacy) can reuse it for the same minimal look.
 */
export default function AuthCard({ title, subtitle, children, footer }: AuthCardProps) {
  return (
    <div className="min-h-screen relative flex items-center justify-center p-4">
      <div className="stage" aria-hidden />
      <div className="w-full max-w-sm relative">
        <div className="text-center mb-4">
          <Link
            to="/"
            aria-label="AgentOS Studio - home"
            className="inline-flex items-center justify-center"
          >
            <LogoIcon size={56} />
          </Link>
        </div>
        <div className="glass-strong rounded-2xl p-5 space-y-3 shadow-glass">
          {title && (
            <h1 className="text-base font-medium text-surface-100">{title}</h1>
          )}
          {subtitle && (
            <p className="text-sm text-surface-400 -mt-1">{subtitle}</p>
          )}
          {children}
        </div>
        {footer}
      </div>
    </div>
  )
}
