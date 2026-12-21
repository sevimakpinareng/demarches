export type Lang = 'fr' | 'en'

export const translations = {
  fr: {
    brand: 'Démarches',
    brandSub: 'Vos démarches administratives en France',
    nav: {
      howItWorks: 'Comment ça marche',
      ask: 'Poser une question',
    },
    hero: {
      kicker: 'Assistant administratif français',
      headline: 'Vos démarches, éclaircies par les sources officielles.',
      sub: "Démarches répond à vos questions d'assurance maladie, de titre de séjour, de CAF ou de compte bancaire en s'appuyant uniquement sur des sources officielles vérifiées — et ne répond jamais au hasard.",
      cta: 'Poser une question',
      ctaSecondary: 'Voir comment ça marche',
    },
    how: {
      title: 'Comment ça marche',
      sub: 'Trois étapes, aucune approximation.',
      step1Title: 'Vous posez votre question',
      step1Body: 'En français ou en anglais — sur la sécurité sociale, la CAF, un titre de séjour ou une démarche bancaire.',
      step2Title: 'Nous consultons les sources officielles',
      step2Body: 'service-public.fr, ameli.fr, la CAF, votre préfecture — jamais le web ouvert, jamais une supposition.',
      step3Title: 'Une réponse sourcée — ou une réponse honnête',
      step3Body: "Si une source officielle couvre votre question, vous recevez une réponse claire, citée. Sinon, Démarches vous le dit sans détour, au lieu d'inventer.",
      step3Tag: "Ce qui nous distingue d'un chatbot générique",
    },
    chat: {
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
    },
    footer: {
      title: 'Sources officielles',
      sub: 'Démarches ne cite que ces sources — jamais le web ouvert.',
      tagline: '© ' + new Date().getFullYear() + ' Démarches. Ne remplace pas un conseil administratif officiel.',
    },
    theme: {
      light: 'Clair',
      dark: 'Sombre',
      system: 'Système',
    },
  },
  en: {
    brand: 'Démarches',
    brandSub: 'Administrative assistant for France, based on official sources',
    nav: {
      howItWorks: 'How it works',
      ask: 'Ask a question',
    },
    hero: {
      kicker: 'French administrative assistant',
      headline: 'Clarity on French paperwork, straight from official sources.',
      sub: 'Démarches answers your questions about health insurance, residence permits, CAF, or bank accounts using only verified official sources — and never guesses.',
      cta: 'Ask a question',
      ctaSecondary: 'See how it works',
    },
    how: {
      title: 'How it works',
      sub: 'Three steps, zero guesswork.',
      step1Title: 'You ask your question',
      step1Body: 'In French or English — about social security, CAF, a residence permit, or banking procedures.',
      step2Title: 'We search official sources',
      step2Body: 'service-public.fr, ameli.fr, CAF, your préfecture — never the open web, never a guess.',
      step3Title: 'A sourced answer — or an honest one',
      step3Body: "If an official source covers your question, you get a clear, cited answer. If not, Démarches tells you plainly instead of making something up.",
      step3Tag: 'What sets this apart from a generic chatbot',
    },
    chat: {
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
    },
    footer: {
      title: 'Official sources',
      sub: 'Démarches only cites these sources — never the open web.',
      tagline: '© ' + new Date().getFullYear() + ' Démarches. Not a substitute for official administrative advice.',
    },
    theme: {
      light: 'Light',
      dark: 'Dark',
      system: 'System',
    },
  },
} as const

export interface Source {
  title: string
  url: string
}
