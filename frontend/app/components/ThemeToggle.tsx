'use client'

import { useEffect, useState } from 'react'

type ThemeChoice = 'light' | 'dark' | 'system'

function applyTheme(choice: ThemeChoice) {
  const root = document.documentElement
  root.classList.remove('light', 'dark')
  if (choice !== 'system') root.classList.add(choice)
  try {
    if (choice === 'system') localStorage.removeItem('dm-theme')
    else localStorage.setItem('dm-theme', choice)
  } catch {
    // ignore (private mode / storage disabled)
  }
}

const ICONS: Record<ThemeChoice, string> = {
  light: '☀',
  dark: '●',
  system: '◐',
}

export default function ThemeToggle({
  labels,
}: {
  labels: { light: string; dark: string; system: string }
}) {
  const [choice, setChoice] = useState<ThemeChoice>('system')
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    // Reading localStorage is only possible once mounted on the client;
    // this one-time sync-on-mount is the documented exception to the rule.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setMounted(true)
    try {
      const stored = localStorage.getItem('dm-theme')
      if (stored === 'dark' || stored === 'light') setChoice(stored)
    } catch {
      // ignore
    }
  }, [])

  function cycle() {
    const order: ThemeChoice[] = ['system', 'light', 'dark']
    const next = order[(order.indexOf(choice) + 1) % order.length]
    setChoice(next)
    applyTheme(next)
  }

  // Avoid rendering a label that could mismatch server/client before mount
  const label = mounted ? labels[choice] : labels.system

  return (
    <button
      type="button"
      onClick={cycle}
      aria-label={`${labels.light} / ${labels.dark} / ${labels.system}: ${label}`}
      title={label}
      className="shrink-0 flex items-center justify-center font-medium rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--surface)] text-[var(--ink-muted)] hover:text-[var(--ink)] hover:border-[var(--border-strong)] transition-colors"
      style={{ width: 34, height: 34, fontSize: 14 }}
    >
      <span aria-hidden="true">{ICONS[choice]}</span>
    </button>
  )
}
