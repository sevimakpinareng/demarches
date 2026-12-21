'use client'

import type { Lang } from '../lib/i18n'
import { translations } from '../lib/i18n'

export default function Hero({ lang }: { lang: Lang }) {
  const t = translations[lang].hero

  return (
    <section id="top" className="relative overflow-hidden">
      {/* Soft background accent */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            'radial-gradient(60% 55% at 50% 0%, var(--accent-soft) 0%, transparent 70%)',
        }}
      />

      <div className="relative mx-auto max-w-[1040px] px-5 sm:px-8 pt-20 pb-16 sm:pt-28 sm:pb-20 text-center">
        <p
          className="dm-rise font-semibold uppercase mb-5 text-[var(--accent)]"
          style={{ fontSize: 12.5, letterSpacing: '0.14em', animationDelay: '0ms' }}
        >
          {t.kicker}
        </p>

        <h1
          className="dm-rise font-semibold text-[var(--ink)] mx-auto"
          style={{
            fontFamily: 'var(--font-display)',
            fontSize: 'clamp(2.1rem, 5vw, 3.6rem)',
            lineHeight: 1.08,
            letterSpacing: '-0.025em',
            maxWidth: 820,
            animationDelay: '90ms',
          }}
        >
          {t.headline}
        </h1>

        <p
          className="dm-rise mx-auto mt-6 text-[var(--ink-muted)]"
          style={{ fontSize: 17, lineHeight: 1.65, maxWidth: 580, animationDelay: '180ms' }}
        >
          {t.sub}
        </p>

        <div className="dm-rise mt-9 flex items-center justify-center gap-3 flex-wrap" style={{ animationDelay: '260ms' }}>
          <a
            href="#ask"
            className="font-semibold no-underline rounded-[var(--radius-md)] text-[var(--accent-contrast)] bg-[var(--accent)] hover:bg-[var(--accent-hover)] transition-colors"
            style={{ padding: '13px 24px', fontSize: 15, boxShadow: 'var(--shadow-accent)' }}
          >
            {t.cta} →
          </a>
          <a
            href="#how-it-works"
            className="font-semibold no-underline rounded-[var(--radius-md)] text-[var(--ink)] bg-transparent border border-[var(--border-strong)] hover:border-[var(--ink-faint)] transition-colors"
            style={{ padding: '13px 24px', fontSize: 15 }}
          >
            {t.ctaSecondary}
          </a>
        </div>
      </div>
    </section>
  )
}
