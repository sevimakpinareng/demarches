'use client'

import { useState } from 'react'
import type { Lang } from './lib/i18n'
import NavBar from './components/NavBar'
import Hero from './components/Hero'
import HowItWorks from './components/HowItWorks'
import Chat from './components/Chat'
import Footer from './components/Footer'

export default function Page() {
  const [lang, setLang] = useState<Lang>('fr')

  return (
    <main className="min-h-screen flex flex-col bg-[var(--bg)]">
      <NavBar lang={lang} setLang={setLang} />
      <Hero lang={lang} />
      <Chat lang={lang} />
      <HowItWorks lang={lang} />
      <Footer lang={lang} />
    </main>
  )
}
