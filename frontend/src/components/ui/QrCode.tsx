import { useEffect, useState } from 'react'
import QRCode from 'qrcode'

/** QR Code gerado no navegador (imagem data:, permitida pela CSP). */
export function QrCode({ texto, tamanho = 160, className = '' }: { texto: string; tamanho?: number; className?: string }) {
  const [src, setSrc] = useState<string | null>(null)
  useEffect(() => {
    QRCode.toDataURL(texto, { width: tamanho * 3, margin: 1, color: { dark: '#064e3b', light: '#ffffff' } })
      .then(setSrc)
      .catch(() => setSrc(null))
  }, [texto, tamanho])
  if (!src) return <div style={{ width: tamanho, height: tamanho }} className={`rounded-lg bg-slate-100 ${className}`} />
  return <img src={src} width={tamanho} height={tamanho} alt={`QR Code: ${texto}`} className={className} />
}
