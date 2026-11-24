// Public language for strings written by the analysis layer.
//
// Shared by App.jsx and the evidence components, so the same sanitisation
// applies wherever analytical prose reaches a reader.
// Turns the analysis's own prose into something a reader can act on.
//
// Two different jobs, and the order matters. The second block renames internal
// vocabulary ("rubric", "verdict"). The first block, added 2026-08-01, removes
// references to things that are not published at all: the project's working
// documents by filename, file paths inside the repository, and amendment
// numbers that a reader has no register to look up. A citation to a document
// nobody outside can open is noise at best, and at worst it reads as a source.
//
// It must run first, because "docs/RUBRICS.md" passed through the rename below
// came out as "docs/assessment method.md".
//
// This is presentation only. No number, finding, confidence or claim is
// altered by anything here — only the way an unreachable artifact is referred
// to. Where a citation carries no meaning for a reader, it is dropped; where it
// does, it is restated in words ("a later rule revision").
export function publicLanguage(text) {
  if (!text) return text
  return text
    // A trailing citation inside a parenthetical that has other content:
    // "(via RBI's States handbook, Amendment 7)".
    .replace(/,\s*Amendments?\s+\d+(?=[),])/g, '')
    // A parenthetical that is nothing but a citation.
    .replace(/\s*\((?:see\s+)?(?:docs\/|RUBRICS|SCOPE|NARRATIVE_FRAMEWORK|Amendments?\s+\d)[^)]*\)/gi, '')
    .replace(/docs\/[A-Za-z_]+\.md(?:#[\w-]+)?/g, 'the published assessment method')
    .replace(/\bSCOPE\s+§[\d.]+/g, 'the published scope')
    .replace(/`?\bdata\/[\w./-]+`?/g, 'the project’s stored copy')
    .replace(/(^|[.!?]\s+)Amendments?\s+\d+\b/g, '$1A later rule revision')
    .replace(/\bAmendments?\s+\d+\b/g, 'a later rule revision')
    .replace(/RUBRICS?\s+([A-Z]\d+)/g, 'the published $1 assessment')
    // The phrase rules must precede the bare-word rule. They did not until
    // 2026-08-01, so "registered rubric" had already become "registered
    // assessment method" by the time its own rule was reached, and none of
    // them ever fired.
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
