import { isEnglish, longDate, t } from './i18n.jsx'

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
        </div>
      </div>
      <div>
        {!isEnglish() && <span>{t('Translated by a computer. Tell us if something reads wrong.')}</span>}
        {generated && <span>{t('Data updated {date}', { date: longDate(generated) })}</span>}
      </div>
    </footer>
  )
}
