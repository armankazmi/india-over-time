// Rewrites internal terms in the prepared text, and removes references to
// documents that readers cannot open. Remove the references first: the renames
// below would change the file names.
export function publicLanguage(text) {
  if (!text) return text
  return text
    // For example, ", Amendment 7" in "(via RBI's States handbook, Amendment 7)".
    .replace(/,\s*Amendments?\s+\d+(?=[),])/g, '')
    // Parentheses that hold only a reference.
    .replace(/\s*\((?:see\s+)?(?:docs\/|RUBRICS|SCOPE|NARRATIVE_FRAMEWORK|Amendments?\s+\d)[^)]*\)/gi, '')
    .replace(/docs\/[A-Za-z_]+\.md(?:#[\w-]+)?/g, 'the published assessment method')
    .replace(/\bSCOPE\s+§[\d.]+/g, 'the published scope')
    .replace(/`?\bdata\/[\w./-]+`?/g, 'the project’s stored copy')
    .replace(/(^|[.!?]\s+)Amendments?\s+\d+\b/g, '$1A later rule revision')
    .replace(/\bAmendments?\s+\d+\b/g, 'a later rule revision')
    .replace(/RUBRICS?\s+([A-Z]\d+)/g, 'the published $1 assessment')
    // Replace phrases before single words, or the phrases never match.
    .replace(/pre-registered rubric/gi, 'published assessment method')
    .replace(/registered rubric/gi, 'published assessment method')
    .replace(/\brubric[’']s\b/gi, 'registered rule’s')
    .replace(/\brubric (threshold|band|test)\b/gi, 'registered $1')
    .replace(/\bRUBRICS?\b/gi, 'assessment method')
    .replace(/\brubric\b/gi, 'assessment method')
    .replace(/\bhypotheses\b/gi, 'questions')
    .replace(/\bhypothesis\b/gi, 'question')
    .replace(/\bverdicts\b/gi, 'findings')
    .replace(/\bverdict\b/gi, 'finding')
    .replace(/not scored/gi, 'not used to reach a headline finding')
}
