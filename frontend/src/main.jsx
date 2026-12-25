import React from 'react'
import { createRoot } from 'react-dom/client'
import { Analytics } from '@vercel/analytics/react'
import { loadLanguage } from './i18n.jsx'
import './styles.css'

// The pages translate their data as they load, so the language comes first.
loadLanguage().then(() => import('./App.jsx')).then(({ default: App }) => {
  createRoot(document.getElementById('root')).render(
    <React.StrictMode>
      <App />
      <Analytics />
    </React.StrictMode>,
  )
})
