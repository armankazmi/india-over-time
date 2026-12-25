import { Suspense, useEffect } from 'react'
import { t } from './i18n.jsx'
import { Shell, Spine } from './layout.jsx'
import { usePath } from './router.jsx'
import { pageAt } from './routes.js'

function Loading() {
  return (
    <Shell article>
      <header className="top"><Spine /></header>
      <main className="page-loading" aria-busy="true">{t('Loading the figures…')}</main>
    </Shell>
  )
}

export default function App() {
  const page = pageAt(usePath())
  const Page = page.component
  useEffect(() => {
    document.title = page.path === '/' ? 'India Over Time' : `${page.label} · India Over Time`
  }, [page])
  return (
    <Suspense key={page.path} fallback={<Loading />}>
      <Page />
    </Suspense>
  )
}
