'use client'

import type { Lang } from '../lib/i18n'
import { translations } from '../lib/i18n'

const SOURCES = [
  { name: 'service-public.fr', url: 'https://www.service-public.fr' },
  { name: 'ameli.fr', url: 'https://www.ameli.fr' },
  { name: 'CAF', url: 'https://www.caf.fr' },
  { name: 'Préfecture', url: 'https://www.prefectures-regions.gouv.fr' },
]

export default function Footer({ lang }: { lang: Lang }) {
  const t = translations[lang].footer

  return (
    <footer className="border-t border-[var(--hairline)] bg-[var(--bg-elevated)]">
      <div className="mx-auto max-w-[1040px] px-5 sm:px-8 py-10">
        <div
          className="font-bold uppercase mb-1 text-[var(--ink-faint)]"
          style={{ fontSize: 11.5, letterSpacing: '0.10em' }}
        >
          {t.title}
        </div>
        <p className="mb-5 text-[var(--ink-muted)]" style={{ fontSize: 13.5 }}>
          {t.sub}
        </p>

        <div className="flex flex-wrap gap-2.5 mb-8">
          {SOURCES.map((s) => (
            <a
              key={s.name}
              href={s.url}
              target="_blank"
              rel="noopener noreferrer"
              className="dm-source-card inline-flex items-center gap-1.5 no-underline font-semibold rounded-[var(--radius-pill)] border border-[var(--hairline)] bg-[var(--surface)] text-[var(--ink-muted)]"
              style={{ fontSize: 12.5, padding: '7px 14px' }}
            >
              <span aria-hidden="true" style={{ color: 'var(--accent)' }}>●</span>
              {s.name}
            </a>
          ))}
        </div>

        <p className="text-[var(--ink-faint)]" style={{ fontSize: 12 }}>
          {t.tagline}
        </p>
      </div>
    </footer>
  )
}
