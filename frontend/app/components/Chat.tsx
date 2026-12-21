'use client'

import { useState } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import type { Lang, Source } from '../lib/i18n'
import { translations } from '../lib/i18n'

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8001'

/* submitted = the question sent to backend (kept even as user edits the input) */
type UIState =
  | { kind: 'idle' }
  | { kind: 'loading'; submitted: string }
  | { kind: 'streaming'; submitted: string; text: string }
  | { kind: 'answer'; submitted: string; text: string; sources: Source[] }
  | { kind: 'error'; submitted: string; message: string }

function getDomain(url: string): string {
  try { return new URL(url).hostname.replace(/^www\./, '') }
  catch { return url }
}

function Avatar() {
  return (
    <div
      className="shrink-0 flex items-center justify-center font-extrabold rounded-[var(--radius-sm)] bg-[var(--accent-soft)] text-[var(--accent)]"
      style={{ width: 34, height: 34, fontSize: 16, marginTop: 1 }}
    >
      D
    </div>
  )
}

export default function Chat({ lang }: { lang: Lang }) {
  const [question, setQuestion] = useState('')
  const [ui, setUi] = useState<UIState>({ kind: 'idle' })
  const labels = translations[lang].chat
  const prefersReducedMotion = useReducedMotion()
  const fadeBlurIn = prefersReducedMotion
    ? {}
    : {
        initial: { opacity: 0, filter: 'blur(4px)', y: 4 },
        animate: { opacity: 1, filter: 'blur(0px)', y: 0 },
        transition: { duration: 0.35, ease: [0.22, 1, 0.36, 1] as [number, number, number, number] },
      }

  async function ask() {
    const q = question.trim()
    if (!q || ui.kind === 'loading' || ui.kind === 'streaming') return
    setUi({ kind: 'loading', submitted: q })

    try {
      const res = await fetch(`${API_URL}/ask/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q }),
      })

      if (!res.ok || !res.body) {
        setUi({ kind: 'error', submitted: q, message: labels.errorService })
        return
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let streamingText = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() ?? ''

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const raw = line.slice(6).trim()
          if (!raw) continue

          try {
            const event = JSON.parse(raw)
            if (event.type === 'token') {
              streamingText += event.content
              setUi({ kind: 'streaming', submitted: q, text: streamingText })
            } else if (event.type === 'done') {
              setUi({ kind: 'answer', submitted: q, text: streamingText, sources: event.sources ?? [] })
            } else if (event.type === 'error') {
              setUi({ kind: 'error', submitted: q, message: event.detail || labels.errorService })
            }
          } catch {
            // malformed JSON — skip
          }
        }
      }
    } catch {
      setUi({ kind: 'error', submitted: q, message: labels.errorNetwork })
    }
  }

  const isLoading = ui.kind === 'loading' || ui.kind === 'streaming'
  const canSubmit = question.trim().length > 0 && !isLoading

  return (
    <section id="ask" className="px-5 sm:px-8 pb-24 pt-4 scroll-mt-20">
      <div className="mx-auto w-full max-w-[820px]">
        <div
          className="overflow-hidden flex flex-col rounded-[var(--radius-lg)] border border-[var(--hairline)] bg-[var(--surface)]"
          style={{ boxShadow: 'var(--shadow-lg)' }}
        >
          <div className="px-7 py-8">
            <div className="mb-6">
              <h2
                className="font-semibold mb-2 text-[var(--ink)]"
                style={{ fontFamily: 'var(--font-display)', fontSize: 26, letterSpacing: '-0.02em', lineHeight: 1.2, margin: '0 0 8px' }}
              >
                {labels.heading}
              </h2>
              <p className="mb-5 text-[var(--ink-muted)]" style={{ fontSize: 15.5, lineHeight: 1.62, margin: '0 0 20px' }}>
                {labels.subheading}
              </p>

              <div
                className="flex items-center gap-2 rounded-[var(--radius-lg)] border border-[var(--hairline)] bg-[var(--bg-elevated)]"
                style={{ padding: '8px 8px 8px 18px', boxShadow: 'var(--shadow-sm)' }}
              >
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && ask()}
                  placeholder={labels.placeholder}
                  disabled={isLoading}
                  className="flex-1 bg-transparent outline-none disabled:opacity-50 text-[var(--ink)]"
                  style={{ fontSize: 15.5, minWidth: 0 }}
                />
                <button
                  onClick={ask}
                  disabled={!canSubmit}
                  className="shrink-0 font-semibold disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1.5 rounded-[var(--radius-sm)] text-[var(--accent-contrast)] bg-[var(--accent)] hover:bg-[var(--accent-hover)] transition-colors"
                  style={{ fontSize: 14.5, padding: '11px 18px', border: 'none', cursor: canSubmit ? 'pointer' : 'not-allowed', boxShadow: 'var(--shadow-accent)' }}
                >
                  {labels.send} <span style={{ fontSize: 15, lineHeight: 1 }}>→</span>
                </button>
              </div>
            </div>

            {ui.kind === 'idle' && (
              <div className="flex flex-wrap gap-2.5 mb-4">
                {labels.examples.map((ex) => (
                  <ExampleChip key={ex} text={ex} onClick={() => setQuestion(ex)} />
                ))}
              </div>
            )}

            {ui.kind !== 'idle' && (
              <div className="space-y-5">
                <div className="flex justify-end">
                  <div
                    className="rounded-[16px_16px_4px_16px] text-[var(--accent-contrast)] bg-[var(--accent)]"
                    style={{ maxWidth: '74%', fontSize: 15, lineHeight: 1.5, padding: '12px 17px', boxShadow: 'var(--shadow-accent)' }}
                  >
                    {ui.submitted}
                  </div>
                </div>

                <div className="flex gap-3.5 items-start">
                  <Avatar />
                  <div className="flex-1 min-w-0 space-y-4">
                    {ui.kind === 'loading' && (
                      <div
                        role="status"
                        className="flex items-center gap-3 rounded-[4px_14px_14px_14px] border border-[var(--hairline)] bg-[var(--surface)]"
                        style={{ padding: '16px 20px', display: 'inline-flex' }}
                      >
                        <span className="flex gap-1">
                          {[0, 0.16, 0.32].map((delay, i) => (
                            <span key={i} className="dm-dot" style={{ animationDelay: `${delay}s` }} />
                          ))}
                        </span>
                        <span className="text-[var(--ink-muted)]" style={{ fontSize: 15 }}>
                          {labels.scanning}
                        </span>
                      </div>
                    )}

                    {ui.kind === 'streaming' && (
                      <motion.div
                        key="streaming"
                        {...fadeBlurIn}
                        aria-live="polite"
                        aria-atomic="false"
                        className="rounded-[4px_14px_14px_14px] border border-[var(--hairline)] bg-[var(--surface)] text-[var(--ink)]"
                        style={{ padding: '20px 22px', fontSize: 15.5, lineHeight: 1.72, boxShadow: 'var(--shadow-sm)', whiteSpace: 'pre-wrap' }}
                      >
                        {ui.text}
                      </motion.div>
                    )}

                    {ui.kind === 'error' && (
                      <div
                        role="alert"
                        className="rounded-[4px_14px_14px_14px] border text-[var(--critical)]"
                        style={{ background: 'var(--critical-soft)', borderColor: 'var(--critical-border)', padding: '14px 18px', fontSize: 14.5 }}
                      >
                        {ui.message}
                      </div>
                    )}

                    {ui.kind === 'answer' && (
                      <>
                        <motion.div
                          key="answer"
                          {...fadeBlurIn}
                          aria-live="polite"
                          aria-atomic="false"
                          className="rounded-[4px_14px_14px_14px] border border-[var(--hairline)] bg-[var(--surface)] text-[var(--ink)]"
                          style={{ padding: '20px 22px', fontSize: 15.5, lineHeight: 1.72, boxShadow: 'var(--shadow-sm)', whiteSpace: 'pre-wrap' }}
                        >
                          {ui.text}
                        </motion.div>

                        {ui.sources.length > 0 ? (
                          <div>
                            <div
                              className="mb-3 font-bold uppercase text-[var(--ink-faint)]"
                              style={{ fontSize: 11.5, letterSpacing: '0.10em' }}
                            >
                              {labels.sourcesLabel}
                            </div>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                              {ui.sources.map((src, i) => (
                                <SourceCard key={i} src={src} />
                              ))}
                            </div>
                          </div>
                        ) : (
                          <div
                            role="status"
                            className="rounded-[4px_12px_12px_12px] border"
                            style={{
                              background: 'var(--critical-soft)',
                              borderColor: 'var(--critical-border)',
                              borderLeft: '3px solid var(--critical)',
                              padding: '16px 18px',
                            }}
                          >
                            <div className="flex gap-3 items-start">
                              <div
                                aria-hidden="true"
                                className="shrink-0 flex items-center justify-center font-bold text-[var(--accent-contrast)]"
                                style={{
                                  width: 22, height: 22, borderRadius: '50%',
                                  background: 'var(--critical)',
                                  fontSize: 13, fontFamily: 'Georgia, serif', fontStyle: 'italic',
                                  marginTop: 1,
                                }}
                              >i</div>
                              <div>
                                <div className="font-bold mb-1.5 text-[var(--critical)]" style={{ fontSize: 14.5 }}>
                                  {labels.noSourceTitle}
                                </div>
                                <div className="leading-relaxed text-[var(--ink-muted)]" style={{ fontSize: 14 }}>
                                  {labels.noSourceBody}
                                </div>
                                <div className="mt-2 leading-relaxed text-[var(--ink-muted)]" style={{ fontSize: 13.5 }}>
                                  {labels.noSourceSuggest}
                                </div>
                              </div>
                            </div>
                          </div>
                        )}
                      </>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}

function ExampleChip({ text, onClick }: { text: string; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="font-medium rounded-[var(--radius-sm)] border border-[var(--hairline)] bg-[var(--surface)] text-[var(--ink-muted)] hover:text-[var(--accent)] hover:border-[var(--accent)] transition-colors"
      style={{ fontSize: 14, padding: '9px 15px', boxShadow: 'var(--shadow-sm)' }}
    >
      {text}
    </button>
  )
}

function SourceCard({ src }: { src: Source }) {
  return (
    <a
      href={src.url}
      target="_blank"
      rel="noopener noreferrer"
      className="dm-source-card block no-underline rounded-[var(--radius-md)] border border-[var(--hairline)] bg-[var(--surface)]"
      style={{ padding: '14px 15px', boxShadow: 'var(--shadow-sm)', display: 'flex', flexDirection: 'column', gap: 8 }}
    >
      <div className="flex items-center justify-between">
        <span className="font-semibold text-[var(--accent)]" style={{ fontSize: 12.5 }}>
          {getDomain(src.url)}
        </span>
        <span aria-hidden="true" className="text-[var(--ink-faint)]" style={{ fontSize: 14, lineHeight: 1, flexShrink: 0 }}>↗</span>
      </div>
      <div className="leading-snug font-semibold text-[var(--ink)]" style={{ fontSize: 14 }}>
        {src.title}
      </div>
    </a>
  )
}
