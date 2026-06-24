'use client'

import { useState } from 'react'

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8001'

type Lang = 'fr' | 'en'

const t = {
  fr: {
    brand: 'Démarches',
    brandSub: 'Assistant pour vos démarches administratives, fondé sur des sources officielles',
    heading: 'Posez une question sur une démarche',
    subheading:
      "Assurance maladie, titre de séjour, CAF ou compte bancaire — les réponses s'appuient uniquement sur des sources officielles.",
    placeholder: 'Saisissez votre question…',
    send: 'Demander',
    scanning: 'Analyse des sources officielles…',
    errorService: 'Le service est temporairement indisponible. Veuillez réessayer plus tard.',
    errorNetwork: 'Impossible de joindre le serveur. Vérifiez votre connexion.',
    sourcesLabel: 'Sources',
    noSourceTitle: 'Aucune source officielle trouvée pour ce sujet.',
    noSourceBody:
      "Démarches répond uniquement à partir de sources officielles vérifiées (service-public.fr, ameli.fr, CAF, préfecture). Cette question sort du champ de ces sources, je ne peux donc pas fournir de réponse fiable.",
    noSourceSuggest:
      "Vous pouvez poser une question sur l'assurance maladie, le titre de séjour, la CAF ou l'ouverture d'un compte bancaire.",
  },
  en: {
    brand: 'Démarches',
    brandSub: 'Administrative assistant for France, based on official sources',
    heading: 'Ask about an administrative procedure',
    subheading:
      'Health insurance, residence permit, CAF, or bank account — answers rely only on official sources.',
    placeholder: 'Type your question…',
    send: 'Ask',
    scanning: 'Scanning official sources…',
    errorService: 'The service is temporarily unavailable. Please try again later.',
    errorNetwork: 'Cannot reach the server. Check your network connection.',
    sourcesLabel: 'Sources',
    noSourceTitle: 'No official source found for this topic.',
    noSourceBody:
      'Démarches only answers from verified official sources (service-public.fr, ameli.fr, CAF, préfecture). This question falls outside the scope of these sources.',
    noSourceSuggest:
      'Try asking about health insurance, a residence permit, CAF, or opening a bank account.',
  },
} as const

interface Source {
  title: string
  url: string
}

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
      className="shrink-0 flex items-center justify-center font-bold"
      style={{
        width: 30, height: 30, borderRadius: 8,
        background: '#eef2fb', color: '#2454d6', fontSize: 14,
        marginTop: 2,
      }}
    >
      D
    </div>
  )
}

export default function Page() {
  const [lang, setLang] = useState<Lang>('fr')
  const [question, setQuestion] = useState('')
  const [ui, setUi] = useState<UIState>({ kind: 'idle' })
  const labels = t[lang]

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
    <main
      className="min-h-screen flex flex-col items-center px-4 py-12"
      style={{ background: '#eef1f6' }}
    >
      <div className="w-full max-w-3xl">
        {/* ── Card ── */}
        <div
          className="overflow-hidden"
          style={{
            background: '#fbfcfe',
            borderRadius: 14,
            boxShadow: '0 1px 2px rgba(16,24,40,.04), 0 12px 40px rgba(16,24,40,.08)',
          }}
        >
          {/* ── Header ── */}
          <header
            className="flex items-center justify-between gap-6 px-8 py-5"
            style={{ borderBottom: '1px solid #eceff4', background: '#ffffff' }}
          >
            <div className="flex items-center gap-3">
              {/* Logo mark */}
              <div
                className="shrink-0 flex items-center justify-center text-white font-bold"
                style={{
                  width: 34, height: 34, borderRadius: 9,
                  background: '#2454d6',
                  boxShadow: '0 2px 6px rgba(36,84,214,.35)',
                  fontSize: 17,
                }}
              >D</div>
              <div>
                <div className="font-bold" style={{ fontSize: 18, color: '#0e1726', letterSpacing: '-0.01em' }}>
                  {labels.brand}
                </div>
                <div style={{ fontSize: 12.5, color: '#8a96aa', marginTop: 1 }}>
                  {labels.brandSub}
                </div>
              </div>
            </div>

            {/* FR / EN toggle */}
            <div
              className="flex shrink-0"
              style={{ padding: 3, background: '#f1f4f9', borderRadius: 9 }}
            >
              {(['fr', 'en'] as Lang[]).map((l) => (
                <button
                  key={l}
                  onClick={() => setLang(l)}
                  aria-label={`Switch to ${l.toUpperCase()}`}
                  className="font-semibold transition-colors"
                  style={{
                    padding: '6px 13px',
                    fontSize: 13,
                    borderRadius: 7,
                    border: 'none',
                    cursor: 'pointer',
                    color: lang === l ? '#0e1726' : '#8a96aa',
                    background: lang === l ? '#fff' : 'transparent',
                    boxShadow: lang === l ? '0 1px 2px rgba(16,24,40,.08)' : 'none',
                  }}
                >
                  {l.toUpperCase()}
                </button>
              ))}
            </div>
          </header>

          {/* ── Body ── */}
          <div className="px-8 py-7">

            {/* Ask area */}
            <div className="mb-7">
              <div
                className="font-bold mb-1"
                style={{ fontSize: 22, color: '#0e1726', letterSpacing: '-0.02em' }}
              >
                {labels.heading}
              </div>
              <div className="mb-4" style={{ fontSize: 14, color: '#76819a' }}>
                {labels.subheading}
              </div>

              {/* Input + button */}
              <div
                className="flex items-center gap-2"
                style={{
                  background: '#fff',
                  border: '1px solid #d8dfea',
                  borderRadius: 12,
                  padding: '6px 6px 6px 18px',
                  boxShadow: '0 1px 2px rgba(16,24,40,.04)',
                }}
              >
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && ask()}
                  placeholder={labels.placeholder}
                  disabled={isLoading}
                  className="flex-1 bg-transparent outline-none disabled:opacity-50"
                  style={{ fontSize: 15, color: '#1d2740', minWidth: 0 }}
                />
                <button
                  onClick={ask}
                  disabled={!canSubmit}
                  className="shrink-0 font-semibold disabled:opacity-40 disabled:cursor-not-allowed"
                  style={{
                    background: '#2454d6',
                    color: '#fff',
                    fontSize: 15,
                    padding: '11px 26px',
                    borderRadius: 9,
                    border: 'none',
                    cursor: canSubmit ? 'pointer' : 'not-allowed',
                    boxShadow: '0 2px 6px rgba(36,84,214,.30)',
                  }}
                >
                  {labels.send}
                </button>
              </div>
            </div>

            {/* ── Conversation ── */}
            {ui.kind !== 'idle' && (
              <div className="space-y-4">

                {/* User bubble */}
                <div className="flex justify-end">
                  <div
                    style={{
                      maxWidth: '78%',
                      background: '#eef2fb',
                      color: '#1d2740',
                      fontSize: 15,
                      lineHeight: 1.5,
                      padding: '12px 18px',
                      borderRadius: '14px 14px 4px 14px',
                    }}
                  >
                    {ui.submitted}
                  </div>
                </div>

                {/* Bot row */}
                <div className="flex gap-3 items-start">
                  <Avatar />
                  <div className="flex-1 min-w-0 space-y-4">

                    {/* Loading dots — ilk token gelene kadar */}
                    {ui.kind === 'loading' && (
                      <div
                        className="flex items-center gap-3"
                        style={{
                          background: '#fff',
                          border: '1px solid #eceff4',
                          borderRadius: '4px 14px 14px 14px',
                          padding: '16px 20px',
                          display: 'inline-flex',
                        }}
                      >
                        <span className="flex gap-1.5">
                          {[0, 0.2, 0.4].map((delay, i) => (
                            <span
                              key={i}
                              className="dm-dot"
                              style={{ animationDelay: `${delay}s` }}
                            />
                          ))}
                        </span>
                        <span style={{ fontSize: 14, color: '#76819a' }}>
                          {labels.scanning}
                        </span>
                      </div>
                    )}

                    {/* Streaming — metin büyüyor */}
                    {ui.kind === 'streaming' && (
                      <div
                        style={{
                          background: '#fff',
                          border: '1px solid #eceff4',
                          borderRadius: '4px 14px 14px 14px',
                          padding: '20px 22px',
                          fontSize: 15,
                          lineHeight: 1.65,
                          color: '#26324a',
                          boxShadow: '0 1px 2px rgba(16,24,40,.03)',
                          whiteSpace: 'pre-wrap',
                        }}
                      >
                        {ui.text}
                      </div>
                    )}

                    {/* Error */}
                    {ui.kind === 'error' && (
                      <div
                        style={{
                          background: '#fef2f2',
                          border: '1px solid #fecaca',
                          borderRadius: '4px 14px 14px 14px',
                          padding: '14px 18px',
                          fontSize: 14,
                          color: '#b91c1c',
                        }}
                      >
                        {ui.message}
                      </div>
                    )}

                    {/* Answer */}
                    {ui.kind === 'answer' && (
                      <>
                        {/* Answer text */}
                        <div
                          style={{
                            background: '#fff',
                            border: '1px solid #eceff4',
                            borderRadius: '4px 14px 14px 14px',
                            padding: '20px 22px',
                            fontSize: 15,
                            lineHeight: 1.65,
                            color: '#26324a',
                            boxShadow: '0 1px 2px rgba(16,24,40,.03)',
                            whiteSpace: 'pre-wrap',
                          }}
                        >
                          {ui.text}
                        </div>

                        {/* Sources or refusal */}
                        {ui.sources.length > 0 ? (
                          <div>
                            <div
                              className="mb-2.5 font-semibold uppercase"
                              style={{ fontSize: 12, letterSpacing: '0.08em', color: '#9aa5b8' }}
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
                          /* Refusal — amber info box */
                          <div
                            style={{
                              background: '#fffaef',
                              border: '1px solid #f5e3b8',
                              borderRadius: '4px 14px 14px 14px',
                              padding: '18px 20px',
                            }}
                          >
                            <div className="flex gap-3 items-start">
                              {/* ℹ icon */}
                              <div
                                className="shrink-0 flex items-center justify-center text-white font-bold"
                                style={{
                                  width: 24, height: 24, borderRadius: '50%',
                                  background: '#f0b429',
                                  fontSize: 14, lineHeight: 1,
                                  marginTop: 2,
                                }}
                                aria-hidden="true"
                              >i</div>
                              <div>
                                <div
                                  className="font-bold mb-1.5"
                                  style={{ fontSize: 15.5, color: '#7a5512' }}
                                >
                                  {labels.noSourceTitle}
                                </div>
                                <div
                                  className="leading-relaxed"
                                  style={{ fontSize: 14, color: '#8a6a23' }}
                                >
                                  {labels.noSourceBody}
                                </div>
                                <div
                                  className="mt-2.5 leading-relaxed"
                                  style={{ fontSize: 13.5, color: '#b08a3e' }}
                                >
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
    </main>
  )
}

function SourceCard({ src }: { src: Source }) {
  return (
    <a
      href={src.url}
      target="_blank"
      rel="noopener noreferrer"
      className="block no-underline"
      style={{
        background: '#fff',
        border: '1px solid #e7ebf2',
        borderRadius: 11,
        padding: '15px 16px',
        boxShadow: '0 1px 2px rgba(16,24,40,.04)',
        transition: 'box-shadow .15s, border-color .15s',
      }}
      onMouseEnter={(e) => {
        const el = e.currentTarget as HTMLElement
        el.style.boxShadow = '0 6px 18px rgba(16,24,40,.10)'
        el.style.borderColor = '#cdd6e6'
      }}
      onMouseLeave={(e) => {
        const el = e.currentTarget as HTMLElement
        el.style.boxShadow = '0 1px 2px rgba(16,24,40,.04)'
        el.style.borderColor = '#e7ebf2'
      }}
    >
      <div className="flex items-start justify-between gap-2">
        <span style={{ fontSize: 11.5, fontWeight: 600, color: '#2454d6', letterSpacing: '0.02em' }}>
          {getDomain(src.url)}
        </span>
        <span style={{ color: '#aeb8c9', fontSize: 15, lineHeight: 1, flexShrink: 0 }}>↗</span>
      </div>
      <div
        className="mt-1.5 leading-snug"
        style={{ fontSize: 14, fontWeight: 600, color: '#1d2740' }}
      >
        {src.title}
      </div>
    </a>
  )
}
