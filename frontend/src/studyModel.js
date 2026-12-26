import * as content from './content/study.js'
import prepared from './data/study.json'
import { t, translated } from './i18n.jsx'

export { AUTHOR } from './content/study.js'
export const { ANSWERS, CHAPTERS, STUDY, UNANSWERED } = translated({ ...content })
// Rows are found by name, so the figures and the text must use the same translations.
export const study = translated(prepared)
export const isIndia = (name) => name === t('India')
