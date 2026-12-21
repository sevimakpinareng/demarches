'use client'

import { motion, useReducedMotion } from 'framer-motion'
import type { Lang } from '../lib/i18n'
import { translations } from '../lib/i18n'

function StepIcon({ step }: { step: 1 | 2 | 3 }) {
  if (step === 1) {
    return (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M8 10.5c0-2.2 1.8-4 4-4s4 1.8 4 4c0 1.5-.8 2.2-1.8 3-.9.7-1.7 1.3-1.7 2.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
        <circle cx="12" cy="19.2" r="1" fill="currentColor" />
      </svg>
    )
  }
  if (step === 2) {
    return (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <rect x="6" y="4" width="10" height="13" rx="1.4" stroke="currentColor" strokeWidth="1.6" />
        <path d="M8.5 8h5M8.5 11h5M8.5 14h3" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" />
        <circle cx="16.3" cy="16.3" r="3" stroke="currentColor" strokeWidth="1.6" />
        <path d="M18.6 18.6 21 21" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      </svg>
    )
  }
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M4 6a2 2 0 0 1 2-2h8l6 6v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M14 4v5a1 1 0 0 0 1 1h5" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M8.5 14.5 11 17l5-5.5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

export default function HowItWorks({ lang }: { lang: Lang }) {
  const t = translations[lang].how
  const prefersReducedMotion = useReducedMotion()

  const reveal = (delay = 0) =>
    prefersReducedMotion
      ? {}
      : {
          initial: { opacity: 0, y: 18 },
          whileInView: { opacity: 1, y: 0 },
          viewport: { once: true, margin: '-80px' },
          transition: { duration: 0.5, delay, ease: [0.22, 1, 0.36, 1] as [number, number, number, number] },
        }

  const steps = [
    { n: 1, title: t.step1Title, body: t.step1Body },
    { n: 2, title: t.step2Title, body: t.step2Body },
  ] as const

  return (
    <section id="how-it-works" className="px-5 sm:px-8 py-20 sm:py-24 scroll-mt-20">
      <div className="mx-auto max-w-[920px]">
        <motion.div {...reveal(0)} className="text-center mb-14">
          <h2
            className="font-semibold text-[var(--ink)]"
            style={{ fontFamily: 'var(--font-display)', fontSize: 'clamp(1.7rem, 3.4vw, 2.3rem)', letterSpacing: '-0.02em' }}
          >
            {t.title}
          </h2>
          <p className="mt-3 text-[var(--ink-muted)]" style={{ fontSize: 16 }}>
            {t.sub}
          </p>
        </motion.div>

        <div className="grid sm:grid-cols-2 gap-5 mb-5">
          {steps.map((s, i) => (
            <motion.div
              key={s.n}
              {...reveal(0.1 + i * 0.1)}
              className="rounded-[var(--radius-lg)] border border-[var(--hairline)] bg-[var(--surface)] p-6"
              style={{ boxShadow: 'var(--shadow-sm)' }}
            >
              <div
                className="flex items-center justify-center mb-4 rounded-[var(--radius-sm)] text-[var(--accent)] bg-[var(--accent-soft)]"
                style={{ width: 40, height: 40 }}
              >
                <StepIcon step={s.n as 1 | 2} />
              </div>
              <div className="font-semibold mb-1.5 text-[var(--ink-faint)]" style={{ fontSize: 12, letterSpacing: '0.08em' }}>
                {String(s.n).padStart(2, '0')}
              </div>
              <h3 className="font-semibold mb-2 text-[var(--ink)]" style={{ fontSize: 17 }}>
                {s.title}
              </h3>
              <p className="text-[var(--ink-muted)]" style={{ fontSize: 14.5, lineHeight: 1.6 }}>
                {s.body}
              </p>
            </motion.div>
          ))}
        </div>

        {/* Step 3 — deliberately emphasized: the product's core bet */}
        <motion.div
          {...reveal(0.3)}
          className="relative overflow-hidden rounded-[var(--radius-xl)] p-7 sm:p-9"
          style={{
            border: '1px solid var(--accent)',
            background:
              'linear-gradient(160deg, var(--accent-soft) 0%, var(--surface) 55%)',
            boxShadow: 'var(--shadow-md)',
          }}
        >
          <div
            aria-hidden="true"
            className="absolute pointer-events-none"
            style={{
              top: -40, right: -40, width: 180, height: 180, borderRadius: '50%',
              background: 'var(--accent)', opacity: 0.08,
            }}
          />
          <div className="relative flex flex-col sm:flex-row gap-6 sm:items-center">
            <div
              className="shrink-0 flex items-center justify-center rounded-[var(--radius-md)] text-[var(--accent-contrast)] bg-[var(--accent)]"
              style={{ width: 56, height: 56 }}
            >
              <StepIcon step={3} />
            </div>
            <div>
              <div
                className="inline-block font-bold uppercase mb-2 rounded-[var(--radius-pill)] text-[var(--accent-contrast)] bg-[var(--accent)]"
                style={{ fontSize: 10.5, letterSpacing: '0.10em', padding: '4px 10px' }}
              >
                {t.step3Tag}
              </div>
              <h3
                className="font-semibold mb-2 text-[var(--ink)]"
                style={{ fontFamily: 'var(--font-display)', fontSize: 'clamp(1.2rem, 2.4vw, 1.6rem)', letterSpacing: '-0.015em' }}
              >
                {t.step3Title}
              </h3>
              <p className="text-[var(--ink-muted)]" style={{ fontSize: 15, lineHeight: 1.65, maxWidth: 560 }}>
                {t.step3Body}
              </p>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  )
}
