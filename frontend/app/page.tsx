'use client'

import { useState } from 'react'

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8001'

type Lang = 'fr' | 'en'

const t = {
  fr: {
    title: 'Démarches',
    subtitle: 'Assistant pour vos démarches administratives en France',
    placeholder: 'Posez votre question… (ex : Comment obtenir ma carte Vitale ?)',
    send: 'Envoyer',
    searching: 'Recherche en cours…',
    errorService:
      'Le service est temporairement indisponible. Veuillez réessayer plus tard.',
    errorNetwork:
      'Impossible de joindre le serveur. Vérifiez votre connexion réseau.',
    sourcesLabel: 'Sources officielles',
    noSource:
      "Je ne dispose d'aucune source officielle pour répondre à cette question. Veuillez consulter directement le site de l'organisme concerné.",
  },
  en: {
    title: 'Démarches',
    subtitle: 'Assistant for administrative procedures in France',
    placeholder: 'Ask your question… (e.g. How do I get my Carte Vitale?)',
    send: 'Send',
    searching: 'Searching…',
    errorService:
      'The service is temporarily unavailable. Please try again later.',
    errorNetwork: 'Cannot reach the server. Check your network connection.',
    sourcesLabel: 'Official sources',
    noSource:
      'No official source is available to answer this question. Please visit the relevant organization’s website directly.',
  },
} as const

interface Source {
  title: string
  url: string
}

type UIState =
  | { kind: 'idle' }
  | { kind: 'loading' }
  | { kind: 'answer'; text: string; sources: Source[] }
  | { kind: 'error'; message: string }

export default function Page() {
  const [lang, setLang] = useState<Lang>('fr')
  const [question, setQuestion] = useState('')
  const [ui, setUi] = useState<UIState>({ kind: 'idle' })
  const labels = t[lang]

  async function ask() {
    const q = question.trim()
    if (!q || ui.kind === 'loading') return
    setUi({ kind: 'loading' })
    try {
      const res = await fetch(`${API_URL}/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q }),
      })
      if (!res.ok) {
        setUi({ kind: 'error', message: labels.errorService })
        return
      }
      const data = await res.json()
      setUi({ kind: 'answer', text: data.answer, sources: data.sources ?? [] })
    } catch {
      setUi({ kind: 'error', message: labels.errorNetwork })
    }
  }

  const isLoading = ui.kind === 'loading'
  const canSubmit = question.trim().length > 0 && !isLoading

  return (
    <main className="min-h-screen bg-gray-50 flex flex-col items-center px-4 py-14">
      {/* ── Header ── */}
      <header className="w-full max-w-2xl mb-10 flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-gray-900">
            {labels.title}
          </h1>
          <p className="mt-1 text-sm text-gray-500">{labels.subtitle}</p>
        </div>

        {/* Language toggle */}
        <div className="flex gap-1.5 mt-1">
          {(['fr', 'en'] as Lang[]).map((l) => (
            <button
              key={l}
              onClick={() => setLang(l)}
              aria-label={`Switch to ${l.toUpperCase()}`}
              className={`px-3 py-1 text-xs rounded-full font-medium transition-colors ${
                lang === l
                  ? 'bg-blue-600 text-white'
                  : 'bg-white text-gray-500 border border-gray-200 hover:border-gray-400'
              }`}
            >
              {l.toUpperCase()}
            </button>
          ))}
        </div>
      </header>

      {/* ── Input ── */}
      <section className="w-full max-w-2xl space-y-6">
        <div className="flex gap-2">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && ask()}
            placeholder={labels.placeholder}
            disabled={isLoading}
            className="flex-1 rounded-lg border border-gray-200 bg-white px-4 py-3 text-sm text-gray-900 placeholder-gray-400 shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:text-gray-400"
          />
          <button
            onClick={ask}
            disabled={!canSubmit}
            className="px-5 py-3 text-sm font-medium rounded-lg bg-blue-600 text-white hover:bg-blue-700 active:bg-blue-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            {isLoading ? labels.searching : labels.send}
          </button>
        </div>

        {/* ── Loading spinner ── */}
        {ui.kind === 'loading' && (
          <div className="flex items-center gap-2 text-sm text-gray-400 px-1">
            <span className="inline-block h-4 w-4 rounded-full border-2 border-gray-200 border-t-blue-500 animate-spin" />
            {labels.searching}
          </div>
        )}

        {/* ── Error ── */}
        {ui.kind === 'error' && (
          <div className="rounded-lg border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">
            {ui.message}
          </div>
        )}

        {/* ── Answer ── */}
        {ui.kind === 'answer' && (
          <div className="space-y-5">
            {/* Answer bubble */}
            <div className="rounded-lg border border-gray-200 bg-white px-5 py-4 text-sm text-gray-800 leading-relaxed whitespace-pre-wrap shadow-sm">
              {ui.text}
            </div>

            {/* Source cards or refusal note */}
            {ui.sources.length > 0 ? (
              <div>
                <p className="mb-2.5 text-xs font-medium uppercase tracking-widest text-gray-400">
                  {labels.sourcesLabel}
                </p>
                <ul className="space-y-2">
                  {ui.sources.map((src, i) => (
                    <li key={i}>
                      <a
                        href={src.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-3 rounded-lg border border-gray-200 bg-white px-4 py-3 shadow-sm hover:border-blue-300 hover:bg-blue-50 transition-colors group"
                      >
                        <span className="shrink-0 flex h-6 w-6 items-center justify-center rounded-full bg-blue-50 text-xs font-semibold text-blue-600 border border-blue-100 group-hover:bg-blue-100">
                          {i + 1}
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="block text-sm font-medium text-gray-800 truncate">
                            {src.title}
                          </span>
                          <span className="block text-xs text-gray-400 truncate">
                            {src.url}
                          </span>
                        </span>
                        <span className="shrink-0 text-gray-300 group-hover:text-blue-400 transition-colors">
                          ↗
                        </span>
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              /* Refusal note — model found no official source */
              <div className="flex gap-3 rounded-lg border border-amber-100 bg-amber-50 px-4 py-3.5 text-sm text-amber-800">
                <span className="shrink-0 mt-0.5 text-amber-400" aria-hidden="true">
                  ⚠
                </span>
                <span>{labels.noSource}</span>
              </div>
            )}
          </div>
        )}
      </section>
    </main>
  )
}
