import { useState } from 'react'
import { SiteFooter } from './SiteFooter.jsx'
import { GENERATED } from './dashboardModel.js'
import { LANGUAGES, chooseLanguage, isEnglish, language, t } from './i18n.jsx'
import { Link, usePath } from './router.jsx'
import { MENU, pageAt } from './routes.js'

export function Shell({ children, article = false }) {
  return (
    <div className={article ? 'app is-article' : 'app'}>
      {children}
      <SiteFooter generated={GENERATED} />
    </div>
  )
}

function MenuBars() {
  return (
    <span className="menu-bars" aria-hidden="true">
      <span /><span /><span />
    </span>
  )
}

function LanguageSelect() {
  return (
    <label className="language-select">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18ZM3 12h18M12 3c-5 5-5 13 0 18M12 3c5 5 5 13 0 18" />
      </svg>
      <select aria-label={isEnglish() ? 'Language' : `${t('Language')} (Language)`} value={language.code} onChange={(event) => chooseLanguage(event.target.value)}>
        {LANGUAGES.map(({ code, name }) => <option key={code} value={code} lang={code}>{name}</option>)}
      </select>
    </label>
  )
}

export function Spine() {
  const [open, setOpen] = useState(false)
  const { menu, onlyEnglish } = pageAt(usePath())
  const close = () => setOpen(false)
  return (
    <>
      <div className="chrome">
        <Link to="/" className="wordmark" onClick={close} aria-label={t('India Over Time, home')}>
          <span className="brand-mark" aria-hidden="true">भा</span>
          <span>India<br />Over Time</span>
        </Link>
        <button
          type="button"
          className="menu-toggle"
          aria-expanded={open}
          aria-controls="page-nav"
          onClick={() => setOpen((was) => !was)}
        >
          <MenuBars />
          <span>{MENU.find((row) => row.path === menu)?.label ?? t('Menu')}</span>
        </button>
        <nav id="page-nav" className={open ? 'spine is-open' : 'spine'} aria-label={t('Pages')}>
          {MENU.map((row) => (
            <Link
              key={row.path}
              to={row.path}
              aria-current={row.path === menu ? 'page' : undefined}
              onClick={close}
            >
              {row.label}
            </Link>
          ))}
        </nav>
        {open && (
          <button
            type="button"
            className="nav-scrim"
            aria-label={t('Close the page menu')}
            onClick={close}
          />
        )}
        <LanguageSelect />
      </div>
      {onlyEnglish && !isEnglish() && <p className="only-english">{t('This page is only in English.')}</p>}
    </>
  )
}

export function IndexShell({ label, current, figure = null, charts = false, children }) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <div className="index-bar">
        <button
          type="button"
          className="index-toggle"
          aria-expanded={open}
          aria-controls="measure-index"
          onClick={() => setOpen((was) => !was)}
        >
          <MenuBars />
          <span>{current}</span>
        </button>
        {figure && figure.value && (
          <p className="index-figure" aria-hidden="true">
            <b>{figure.value}</b>
            {figure.unit && <span>{figure.unit}</span>}
          </p>
        )}
      </div>
      <nav
        id="measure-index"
        className={[
          'index',
          charts ? 'is-charts' : null,
          open ? 'is-open' : null,
        ].filter(Boolean).join(' ')}
        aria-label={label}
        onClick={(event) => {
          if (event.target.closest('button')) setOpen(false)
        }}
      >
        {children}
      </nav>
      {open && (
        <button
          type="button"
          className="nav-scrim"
          aria-label={`Close the ${label} list`}
          onClick={() => setOpen(false)}
        />
      )}
    </>
  )
}
