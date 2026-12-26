import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import pageHeads from './scripts/pageHeads.js'

export default defineConfig({
  plugins: [react(), pageHeads()],
})
