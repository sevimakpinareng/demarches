'use client'

import type { Lang } from '../lib/i18n'
import { translations } from '../lib/i18n'
import ThemeToggle from './ThemeToggle'

export default function NavBar({
  lang,
  setLang,
}: {
  lang: Lang
  setLang: (l: Lang) => void
}) {
  const t = translations[lang]

  return (
    <header
      className="sticky top-0 z-40 w-full border-b border-[var(--border)] backdrop-blur"
      style={{ background: 'color-mix(in srgb, var(--bg) 82%, transparent)' }}
    >
      <div className="mx-auto max-w-[1040px] px-5 sm:px-8 h-[64px] flex items-center justify-between gap-6">
        <a href="#top" className="flex items-center gap-2.5 shrink-0 no-underline">
          <div
            className="shrink-0 flex items-center justify-center font-extrabold text-[var(--accent-contrast)] bg-[var(--accent)] rounded-[var(--radius-sm)]"
            style={{ width: 32, height: 32, fontSize: 16 }}
          >
            D
          </div>
          <span
            className="font-semibold text-[var(--ink)]"
            style={{ fontFamily: 'var(--font-display)', fontSize: 18, letterSpacing: '-0.01em' }}
          >
            {t.brand}
          </span>
        </a>

        <nav className="hidden sm:flex items-center gap-6 text-sm">
          <a href="#ask" className="text-[var(--ink-muted)] hover:text-[var(--ink)] transition-colors no-underline">
            {t.nav.ask}
          </a>
          <a href="#how-it-works" className="text-[var(--ink-muted)] hover:text-[var(--ink)] transition-colors no-underline">
            {t.nav.howItWorks}
          </a>
        </nav>

        <div className="flex items-center gap-2.5 shrink-0">
          <div
            className="flex shrink-0 rounded-[var(--radius-sm)] bg-[var(--surface-alt)]"
            style={{ padding: 3, gap: 2 }}
          >
            {(['fr', 'en'] as Lang[]).map((l) => (
              <button
                key={l}
                onClick={() => setLang(l)}
                aria-pressed={lang === l}
                aria-label={`Switch to ${l.toUpperCase()}`}
                className="font-semibold rounded-[calc(var(--radius-sm)-2px)] transition-colors"
                style={{
                  padding: '6px 12px',
                  fontSize: 13,
                  border: 'none',
                  cursor: 'pointer',
                  color: lang === l ? 'var(--ink)' : 'var(--ink-faint)',
                  background: lang === l ? 'var(--surface)' : 'transparent',
                  boxShadow: lang === l ? 'var(--shadow-sm)' : 'none',
                }}
              >
                {l.toUpperCase()}
              </button>
            ))}
          </div>

          <ThemeToggle labels={t.theme} />
        </div>
      </div>
    </header>
  )
}
