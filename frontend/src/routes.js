import { lazy } from 'react'

export const PAGES = [
  { path: '/', label: 'Dashboard', component: lazy(() => import('./pages/DashboardPage.jsx')) },
  { path: '/today', label: 'India today', component: lazy(() => import('./pages/TodayPage.jsx')) },
  { path: '/since-2005', label: 'Since 2005', component: lazy(() => import('./pages/SincePage.jsx')) },
  { path: '/before-after-2014', label: 'Before & after 2014', component: lazy(() => import('./pages/DecadesPage.jsx')) },
  { path: '/world', label: 'India & the world', component: lazy(() => import('./pages/WorldPage.jsx')) },
  { path: '/states', label: 'Across states', component: lazy(() => import('./pages/StatesPage.jsx')) },
  { path: '/long-record', label: 'The long record', component: lazy(() => import('./pages/LongRecordPage.jsx')) },
  // These pages have an address but are left out of the menu.
  { path: '/measure/infant-deaths', label: 'Infant deaths', component: lazy(() => import('./pages/InfantDeathsPage.jsx')), hidden: true },
  { path: '/study/economic-growth', label: 'Growth study', component: lazy(() => import('./pages/GrowthStudyPage.jsx')), hidden: true },
  { path: '/rbi', label: 'RBI data explorer', component: lazy(() => import('./pages/RbiExplorerPage.jsx')), hidden: true },
  { path: '/findings', label: 'Findings', component: lazy(() => import('./pages/FindingsPage.jsx')) },
  { path: '/method', label: 'Method & sources', component: lazy(() => import('./pages/MethodPage.jsx')) },
]

export const measurePath = (id) => `/measure/${id}`

// The dashboard also answers for the measures it opens, and for unknown addresses.
export const pageAt = (path) => PAGES.find((page) => page.path === path) ?? PAGES[0]
