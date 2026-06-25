'use client'

import { useState } from 'react'

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8001'

type Lang = 'fr' | 'en'

const t = {
  fr: {
    brand: 'Démarches',
    brandSub: 'Vos démarches administratives en France',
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
    examples: [
      'Comment obtenir ma carte Vitale ?',
      "Comment m'inscrire à la sécurité sociale ?",
      "Comment demander l'APL ?",
      'Comment ouvrir un compte bancaire ?',
    ],
    trustLine: 'Sources : service-public.fr · ameli.fr · CAF · préfecture',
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
    examples: [
      'How do I get my carte Vitale?',
      'How do I register with social security?',
      'How do I apply for APL?',
      'How do I open a bank account?',
    ],
    trustLine: 'Sources: service-public.fr · ameli.fr · CAF · préfecture',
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
      className="shrink-0 flex items-center justify-center font-extrabold"
      style={{
        width: 34, height: 34, borderRadius: 9,
        background: '#eef2fd', color: '#2454d6', fontSize: 16,
        marginTop: 1,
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
      className="min-h-screen flex flex-col items-center px-4 py-10"
      style={{ background: '#f3f5fb' }}
    >
      <div className="w-full max-w-[820px]">
        {/* ── Card ── */}
        <div
          className="overflow-hidden flex flex-col"
          style={{
            background: 'radial-gradient(135% 95% at 50% -5%, #ffffff 0%, #f7f9fc 58%, #f3f5fb 100%)',
            borderRadius: 16,
            border: '1px solid #e8eaf0',
            boxShadow: '0 1px 3px rgba(16,24,40,.06), 0 28px 64px -28px rgba(16,24,40,.20)',
          }}
        >
          {/* ── Header ── */}
          <header
            className="flex items-center justify-between gap-6 px-7 py-[18px]"
            style={{
              borderBottom: '1px solid #ecedf3',
              background: 'rgba(255,255,255,0.65)',
              backdropFilter: 'blur(8px)',
            }}
          >
            <div className="flex items-center gap-3">
              {/* Logo mark */}
              <div
                className="shrink-0 flex items-center justify-center text-white font-extrabold"
                style={{
                  width: 38, height: 38, borderRadius: 10,
                  background: 'linear-gradient(158deg,#3d6ae3,#2454d6)',
                  boxShadow: '0 5px 14px -4px rgba(36,84,214,.55)',
                  fontSize: 19,
                }}
              >D</div>
              <div>
                <div className="font-bold" style={{ fontSize: 16, color: '#1a1d24', letterSpacing: '-0.01em' }}>
                  {labels.brand}
                </div>
                <div style={{ fontSize: 12.5, color: '#6b7280', marginTop: 1 }}>
                  {labels.brandSub}
                </div>
              </div>
            </div>

            {/* FR / EN toggle */}
            <div
              className="flex shrink-0"
              style={{ padding: 3, background: '#eef0f5', borderRadius: 9, gap: 2 }}
            >
              {(['fr', 'en'] as Lang[]).map((l) => (
                <button
                  key={l}
                  onClick={() => setLang(l)}
                  aria-label={`Switch to ${l.toUpperCase()}`}
                  className="font-semibold"
                  style={{
                    padding: '6px 14px',
                    fontSize: 13,
                    borderRadius: 7,
                    border: 'none',
                    cursor: 'pointer',
                    color: lang === l ? '#1a1d24' : '#6b7280',
                    background: lang === l ? '#fff' : 'transparent',
                    boxShadow: lang === l ? '0 1px 2px rgba(16,24,40,.10)' : 'none',
                    transition: 'background .15s, color .15s, box-shadow .15s',
                  }}
                >
                  {l.toUpperCase()}
                </button>
              ))}
            </div>
          </header>

          {/* ── Body ── */}
          <div className="px-7 py-8">

            {/* ── Heading + input ── */}
            <div className="mb-6">
              <h1
                className="font-bold mb-2"
                style={{ fontSize: 28, color: '#161922', letterSpacing: '-0.022em', lineHeight: 1.2, margin: '0 0 8px' }}
              >
                {labels.heading}
              </h1>
              <p className="mb-5" style={{ fontSize: 15.5, color: '#5b6472', lineHeight: 1.62, margin: '0 0 20px' }}>
                {labels.subheading}
              </p>

              {/* Input + button */}
              <div
                className="flex items-center gap-2"
                style={{
                  background: '#fff',
                  border: '1px solid #e3e6ee',
                  borderRadius: 14,
                  padding: '8px 8px 8px 18px',
                  boxShadow: '0 1px 2px rgba(16,24,40,.04), 0 16px 36px -18px rgba(36,84,214,.22)',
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
                  style={{ fontSize: 15.5, color: '#1a1d24', minWidth: 0 }}
                />
                <button
                  onClick={ask}
                  disabled={!canSubmit}
                  className="shrink-0 font-semibold disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1.5"
                  style={{
                    background: '#2454d6',
                    color: '#fff',
                    fontSize: 14.5,
                    padding: '11px 18px',
                    borderRadius: 10,
                    border: 'none',
                    cursor: canSubmit ? 'pointer' : 'not-allowed',
                    boxShadow: '0 2px 8px -2px rgba(36,84,214,.50)',
                    transition: 'background .15s, transform .15s, box-shadow .15s',
                  }}
                  onMouseEnter={(e) => {
                    if (!canSubmit) return
                    const el = e.currentTarget as HTMLElement
                    el.style.background = '#3d6ae3'
                    el.style.transform = 'translateY(-1px)'
                    el.style.boxShadow = '0 7px 18px -5px rgba(36,84,214,.60)'
                  }}
                  onMouseLeave={(e) => {
                    const el = e.currentTarget as HTMLElement
                    el.style.background = '#2454d6'
                    el.style.transform = ''
                    el.style.boxShadow = '0 2px 8px -2px rgba(36,84,214,.50)'
                  }}
                >
                  {labels.send} <span style={{ fontSize: 15, lineHeight: 1 }}>→</span>
                </button>
              </div>
            </div>

            {/* ── Example chips (idle only) ── */}
            {ui.kind === 'idle' && (
              <div className="flex flex-wrap gap-2.5 mb-4">
                {labels.examples.map((ex) => (
                  <ExampleChip key={ex} text={ex} onClick={() => setQuestion(ex)} />
                ))}
              </div>
            )}

            {/* ── Conversation ── */}
            {ui.kind !== 'idle' && (
              <div className="space-y-5">

                {/* User bubble */}
                <div className="flex justify-end">
                  <div
                    style={{
                      maxWidth: '74%',
                      background: '#2454d6',
                      color: '#fff',
                      fontSize: 15,
                      lineHeight: 1.5,
                      padding: '12px 17px',
                      borderRadius: '16px 16px 4px 16px',
                      boxShadow: '0 5px 14px -5px rgba(36,84,214,.45)',
                    }}
                  >
                    {ui.submitted}
                  </div>
                </div>

                {/* Bot row */}
                <div className="flex gap-3.5 items-start">
                  <Avatar />
                  <div className="flex-1 min-w-0 space-y-4">

                    {/* Loading dots */}
                    {ui.kind === 'loading' && (
                      <div
                        className="flex items-center gap-3"
                        style={{
                          background: '#fff',
                          border: '1px solid #ecedf3',
                          borderRadius: '4px 14px 14px 14px',
                          padding: '16px 20px',
                          display: 'inline-flex',
                        }}
                      >
                        <span className="flex gap-1">
                          {[0, 0.16, 0.32].map((delay, i) => (
                            <span
                              key={i}
                              className="dm-dot"
                              style={{ animationDelay: `${delay}s` }}
                            />
                          ))}
                        </span>
                        <span style={{ fontSize: 15, color: '#5b6472' }}>
                          {labels.scanning}
                        </span>
                      </div>
                    )}

                    {/* Streaming */}
                    {ui.kind === 'streaming' && (
                      <div
                        style={{
                          background: '#fff',
                          border: '1px solid #ecedf3',
                          borderRadius: '4px 14px 14px 14px',
                          padding: '20px 22px',
                          fontSize: 15.5,
                          lineHeight: 1.72,
                          color: '#272c36',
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
                          fontSize: 14.5,
                          color: '#b91c1c',
                        }}
                      >
                        {ui.message}
                      </div>
                    )}

                    {/* Answer */}
                    {ui.kind === 'answer' && (
                      <>
                        <div
                          style={{
                            background: '#fff',
                            border: '1px solid #ecedf3',
                            borderRadius: '4px 14px 14px 14px',
                            padding: '20px 22px',
                            fontSize: 15.5,
                            lineHeight: 1.72,
                            color: '#272c36',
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
                              className="mb-3 font-bold uppercase"
                              style={{ fontSize: 11.5, letterSpacing: '0.10em', color: '#8b93a0' }}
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
                            style={{
                              background: '#fdf8ec',
                              border: '1px solid #f0dcae',
                              borderLeft: '3px solid #e0a93b',
                              borderRadius: '4px 12px 12px 12px',
                              padding: '16px 18px',
                            }}
                          >
                            <div className="flex gap-3 items-start">
                              <div
                                className="shrink-0 flex items-center justify-center text-white font-bold"
                                style={{
                                  width: 22, height: 22, borderRadius: '50%',
                                  background: '#e0a93b',
                                  fontSize: 13, fontFamily: 'Georgia, serif', fontStyle: 'italic',
                                  marginTop: 1,
                                }}
                                aria-hidden="true"
                              >i</div>
                              <div>
                                <div
                                  className="font-bold mb-1.5"
                                  style={{ fontSize: 14.5, color: '#8a6315' }}
                                >
                                  {labels.noSourceTitle}
                                </div>
                                <div
                                  className="leading-relaxed"
                                  style={{ fontSize: 14, color: '#7a6320' }}
                                >
                                  {labels.noSourceBody}
                                </div>
                                <div
                                  className="mt-2 leading-relaxed"
                                  style={{ fontSize: 13.5, color: '#8a6a23' }}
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

          {/* ── Footer trust line ── */}
          <footer
            className="text-center"
            style={{ padding: '14px 28px 16px', borderTop: '1px solid #ecedf3' }}
          >
            <span style={{ fontSize: 12.5, color: '#9aa1ad' }}>{labels.trustLine}</span>
          </footer>
        </div>
      </div>
    </main>
  )
}

function ExampleChip({ text, onClick }: { text: string; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      className="font-medium"
      style={{
        fontFamily: 'inherit',
        border: '1px solid #e3e6ee',
        background: '#fff',
        color: '#374151',
        fontSize: 14,
        padding: '9px 15px',
        borderRadius: 10,
        cursor: 'pointer',
        boxShadow: '0 1px 2px rgba(16,24,40,.04)',
        transition: 'all .17s ease',
      }}
      onMouseEnter={(e) => {
        const el = e.currentTarget as HTMLElement
        el.style.transform = 'translateY(-2px)'
        el.style.borderColor = '#c3d0f5'
        el.style.boxShadow = '0 9px 20px -9px rgba(36,84,214,.30)'
        el.style.color = '#2454d6'
      }}
      onMouseLeave={(e) => {
        const el = e.currentTarget as HTMLElement
        el.style.transform = ''
        el.style.borderColor = '#e3e6ee'
        el.style.boxShadow = '0 1px 2px rgba(16,24,40,.04)'
        el.style.color = '#374151'
      }}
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
      className="block no-underline"
      style={{
        background: '#fff',
        border: '1px solid #e6e8ee',
        borderRadius: 12,
        padding: '14px 15px',
        boxShadow: '0 1px 2px rgba(16,24,40,.05)',
        transition: 'all .17s ease',
        display: 'flex',
        flexDirection: 'column',
        gap: 8,
      }}
      onMouseEnter={(e) => {
        const el = e.currentTarget as HTMLElement
        el.style.transform = 'translateY(-2px)'
        el.style.boxShadow = '0 11px 24px -9px rgba(16,24,40,.17)'
        el.style.borderColor = '#cfd9f4'
      }}
      onMouseLeave={(e) => {
        const el = e.currentTarget as HTMLElement
        el.style.transform = ''
        el.style.boxShadow = '0 1px 2px rgba(16,24,40,.05)'
        el.style.borderColor = '#e6e8ee'
      }}
    >
      <div className="flex items-center justify-between">
        <span style={{ fontSize: 12.5, fontWeight: 600, color: '#2454d6' }}>
          {getDomain(src.url)}
        </span>
        <span style={{ color: '#9aa1ad', fontSize: 14, lineHeight: 1, flexShrink: 0 }}>↗</span>
      </div>
      <div
        className="leading-snug"
        style={{ fontSize: 14, fontWeight: 600, color: '#1f2430' }}
      >
        {src.title}
      </div>
    </a>
  )
}
