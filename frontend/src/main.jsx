import React from 'react'
import { createRoot } from 'react-dom/client'
import App from 'virtual:india-over-time'
import './styles.css'

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
