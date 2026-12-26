import { useState } from 'react'
import { saveFile } from './downloads.js'
import { isEnglish, language, t } from './i18n.jsx'

// Share opens the phone's share menu, or copies the link where there is none.
// Each file is { label, name, make }, where `make` returns the Blob to save.
export function ShareRow({ title, text, path, files = [] }) {
  const [copied, setCopied] = useState(false)

  const share = async () => {
    const address = `${window.location.origin}${path}`
    const url = isEnglish() ? address : `${address}${path.includes('?') ? '&' : '?'}lang=${language.code}`
    // Closing the share menu rejects the promise, which is not an error.
    if (navigator.share) return navigator.share({ title, text, url }).catch(() => {})
    await navigator.clipboard.writeText(url)
    setCopied(true)
  }

  return (
    <div className="share-row">
      <button type="button" onClick={share}>{t('Share')}</button>
      {files.map(({ label, name, make }) => (
        <button key={name} type="button" onClick={async () => saveFile(await make(), name)}>{label}</button>
      ))}
      <span role="status">{copied && t('Link copied')}</span>
    </div>
  )
}
