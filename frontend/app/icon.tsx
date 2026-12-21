import { ImageResponse } from 'next/og'

export const dynamic = 'force-static'

export const size = { width: 64, height: 64 }
export const contentType = 'image/png'

export default function Icon() {
  return new ImageResponse(
    (
      <div
        style={{
          width: '100%',
          height: '100%',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: '#1d3a8f',
          borderRadius: 14,
          color: '#ffffff',
          fontSize: 38,
          fontWeight: 700,
          fontFamily: 'Georgia, serif',
        }}
      >
        D
      </div>
    ),
    { ...size }
  )
}
