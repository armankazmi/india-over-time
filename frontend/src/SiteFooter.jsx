import { isEnglish, longDate, t } from './i18n.jsx'
import { REPOSITORY } from './links.js'

function InstagramIcon() {
  return (
    <svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor"
      strokeWidth="1.9" aria-hidden="true" focusable="false">
      <rect x="2.6" y="2.6" width="18.8" height="18.8" rx="5.4" />
      <circle cx="12" cy="12" r="4.1" />
      <circle cx="17.4" cy="6.6" r="1.15" fill="currentColor" stroke="none" />
    </svg>
  )
}

function XIcon() {
  return (
    <svg viewBox="0 0 24 24" width="17" height="17" fill="currentColor" aria-hidden="true" focusable="false">
      <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
    </svg>
  )
}

function GitHubIcon() {
  return (
    <svg viewBox="0 0 16 16" width="18" height="18" fill="currentColor" aria-hidden="true" focusable="false">
      <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z" />
    </svg>
  )
}

export function SiteFooter({ generated }) {
  return (
    <footer className="site-footer">
      <div>
        <strong>India Over Time</strong>
        <span>{t('Public evidence, explained with its limits.')}</span>
      </div>
      <div className="footer-contact">
        <span>{t('Queries, suggestions or feedback')}</span>
        <a href="mailto:indiaoutcomes@gmail.com">indiaoutcomes@gmail.com</a>
        <span className="footer-follow-label">{t('Follow')}</span>
        <div className="footer-social">
          <a href="https://instagram.com/india_over_time" target="_blank" rel="noopener noreferrer"
            title="india_over_time on Instagram" aria-label="India Over Time on Instagram">
            <InstagramIcon />
          </a>
          <a href="https://x.com/IndiaOverTime" target="_blank" rel="noopener noreferrer"
            title="@IndiaOverTime on X" aria-label="India Over Time on X">
            <XIcon />
          </a>
          <a className="footer-github" href={REPOSITORY} target="_blank" rel="noopener noreferrer"
            title="India Over Time on GitHub" aria-label="India Over Time on GitHub">
            <GitHubIcon /> GitHub
          </a>
        </div>
      </div>
      <div>
        {!isEnglish() && <span>{t('Translated by a computer. Tell us if something reads wrong.')}</span>}
        {generated && <span>{t('Data updated {date}', { date: longDate(generated) })}</span>}
      </div>
    </footer>
  )
}
