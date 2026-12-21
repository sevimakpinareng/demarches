import { ImageResponse } from 'next/og'

export const dynamic = 'force-static'

export const size = { width: 1200, height: 630 }
export const contentType = 'image/png'

export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: '100%',
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          padding: '80px 96px',
          background: '#f6f3ec',
          position: 'relative',
        }}
      >
        <div
          style={{
            position: 'absolute',
            top: -120,
            right: -120,
            width: 420,
            height: 420,
            borderRadius: '50%',
            background: '#e8ecf8',
          }}
        />
        <div style={{ display: 'flex', alignItems: 'center', gap: 18, marginBottom: 40 }}>
          <div
            style={{
              width: 56,
              height: 56,
              borderRadius: 14,
              background: '#1d3a8f',
              color: '#ffffff',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: 30,
              fontWeight: 700,
              fontFamily: 'Georgia, serif',
            }}
          >
            D
          </div>
          <div style={{ fontSize: 28, fontWeight: 600, color: '#191a1f', fontFamily: 'Georgia, serif' }}>
            Démarches
          </div>
        </div>
        <div
          style={{
            fontSize: 56,
            fontWeight: 600,
            color: '#191a1f',
            fontFamily: 'Georgia, serif',
            lineHeight: 1.15,
            letterSpacing: '-0.02em',
            maxWidth: 820,
          }}
        >
          Vos démarches, éclaircies par les sources officielles.
        </div>
        <div style={{ marginTop: 28, fontSize: 22, color: '#5c5a4e', maxWidth: 680 }}>
          service-public.fr · ameli.fr · CAF · préfecture
        </div>
      </div>
    ),
    { ...size }
  )
}
