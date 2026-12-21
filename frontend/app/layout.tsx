import type { Metadata } from "next";
import { Public_Sans, Fraunces } from "next/font/google";
import "./globals.css";

const publicSans = Public_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  style: ["normal", "italic"],
  variable: "--font-public-sans",
});

const fraunces = Fraunces({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  style: ["normal", "italic"],
  variable: "--font-display",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://demarches.app"),
  title: "Démarches — Vos démarches administratives, éclaircies",
  description:
    "Assistant RAG pour les démarches administratives en France — carte Vitale, sécurité sociale, CAF et plus. Réponses fondées uniquement sur des sources officielles.",
  openGraph: {
    title: "Démarches — Vos démarches administratives, éclaircies",
    description:
      "Réponses aux questions administratives françaises, fondées uniquement sur des sources officielles vérifiées.",
    url: "https://demarches.app",
    siteName: "Démarches",
    locale: "fr_FR",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Démarches — Vos démarches administratives, éclaircies",
    description:
      "Réponses aux questions administratives françaises, fondées uniquement sur des sources officielles vérifiées.",
  },
};

/* Applies the stored/system theme before paint, so there is no flash
   of the wrong theme on load. Runs as a blocking inline script. */
const themeInitScript = `
(function () {
  try {
    var stored = localStorage.getItem('dm-theme');
    var root = document.documentElement;
    if (stored === 'dark') root.classList.add('dark');
    else if (stored === 'light') root.classList.add('light');
  } catch (e) {}
})();
`;

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="fr"
      className={`${publicSans.variable} ${fraunces.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="min-h-full flex flex-col" suppressHydrationWarning>
        {children}
      </body>
    </html>
  );
}
