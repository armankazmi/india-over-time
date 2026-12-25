import { lazy } from 'react'
import { CHAPTERS, UNANSWERED } from './content/study.js'
import { measureAt } from './dashboardModel.js'

export const MENU = [
  { path: '/', label: 'Dashboard', component: lazy(() => import('./pages/DashboardPage.jsx')) },
  { path: '/states', label: 'States', component: lazy(() => import('./pages/StatesPage.jsx')) },
  { path: '/world', label: 'World', component: lazy(() => import('./pages/WorldPage.jsx')) },
  { path: '/study', label: 'Study', component: lazy(() => import('./pages/StudyPage.jsx')) },
  { path: '/method', label: 'Method', component: lazy(() => import('./pages/MethodPage.jsx')) },
]

const MeasurePage = lazy(() => import('./pages/MeasurePage.jsx'))
const ChapterPage = lazy(() => import('./pages/ChapterPage.jsx'))
const OWN_CHAPTER_PAGES = {
  'economic-growth': lazy(() => import('./pages/GrowthStudyPage.jsx')),
  [UNANSWERED.id]: lazy(() => import('./pages/UnansweredPage.jsx')),
}

export const measurePath = (id) => `/measure/${id}`
export const chapterPath = (id) => `/study/${id}`
export const topicPath = (id) => `/?topic=${id}`
export const statePath = (id) => `/states?state=${id}`
export const worldPath = (measure, countries) => `/world?measure=${measure}${countries ? `&with=${countries}` : ''}`
export const stateMapPath = (measure) => `/states?show=${measure}`

// These pages are not in the menu. `menu` is the menu item they belong to, if any.
const OTHER_PAGES = [
  { path: '/today', label: 'India today', menu: '/', component: lazy(() => import('./pages/TodayPage.jsx')) },
  { path: '/since-2005', label: 'Since 2005', menu: '/', component: lazy(() => import('./pages/SincePage.jsx')) },
  { path: '/long-record', label: 'The long record', menu: '/', component: lazy(() => import('./pages/LongRecordPage.jsx')) },
  { path: '/findings', label: 'Findings', menu: '/study', component: lazy(() => import('./pages/FindingsPage.jsx')) },
  { path: '/before-after-2014', label: 'Before & after 2014', menu: '/study', component: lazy(() => import('./pages/DecadesPage.jsx')) },
  { path: '/rbi', label: 'RBI data explorer', component: lazy(() => import('./pages/RbiExplorerPage.jsx')) },
  ...[...CHAPTERS, UNANSWERED].map(({ id, topic }) => ({
    path: chapterPath(id), label: topic, menu: '/study', component: OWN_CHAPTER_PAGES[id] ?? ChapterPage,
  })),
]
const PAGES = [...MENU.map((page) => ({ ...page, menu: page.path })), ...OTHER_PAGES]

// An unknown address opens the dashboard.
export function pageAt(path) {
  const measure = measureAt(path)
  if (measure) return { path, label: measure.title, menu: '/', component: MeasurePage }
  return PAGES.find((page) => page.path === path) ?? PAGES[0]
}
