// The quality lock (the creator, Nov 17, 2026: "make it super strict about going through the steps and following the
// plugin… score every version… an independent reviewer"). Reads the review report (REVIEW.md, written by
// production/tools/review.py --stage N) and says what's missing before an AI's version reaches the person:
// - "## What I saw" written and the "## Visual floor" resolved;
// - the stage and its lock: the stage's tools ran (review.py checks it against what they leave in the piece);
// - the independent reviewer's score (the reel-reviewer agent), 1 to 10 per axis, every axis at 8 or more, and its verdict;
// - the checks in production/REVIEWER.md (what the person saw and a reviewer didn't), all done and none failing.
// Strict but never a dead end: only the person can decide to skip something, and it's written down with their words.
// 2-round cap (the creator, Nov 30, 2026: "put the 2-round cap"): if the reviewer returns "Fix" twice in a row in the
// same stage since the last thing the person saw, the second one is shown anyway (--round-cap), with what's still
// pending written in the note. It only relaxes the score and the failing checks; everything else is still required.

export const MIN_SCORE = 8;
export const ROUND_CAP = 2;
/** File Montage leaves next to the report when the version reaches the person: rounds are counted from there. */
export const SHOWN = 'SHOWN';

const noComments = (s) => s.replace(/<!--[\s\S]*?-->/g, '');

/** The text of a section (## or ###) up to the next one of the same or higher level; null if it's missing. */
export function section(text, title) {
  const lines = text.split('\n');
  const i = lines.findIndex((l) => /^#{2,3}\s/.test(l) && l.replace(/^#+\s*/, '').trim().startsWith(title));
  if (i < 0) return null;
  const level = lines[i].match(/^#+/)[0].length;
  const end = lines.findIndex((l, j) => j > i && /^#+\s/.test(l) && l.match(/^#+/)[0].length <= level);
  return noComments(lines.slice(i + 1, end < 0 ? undefined : end).join('\n'));
}

export function readReview(text) {
  const whatISaw = (section(text, 'What I saw') || '').trim();
  // Close-ups (Dec 8, 2026): each one ticked [x] and with what was seen after the last "·"
  const closeups = (section(text, 'Close-ups') || '').split('\n').map((l) => l.trim()).filter((l) => /^- \[[ x]\]/i.test(l));
  const closeupsPending = closeups.filter((l) => /^- \[ \]/.test(l) || !/\.jpg\s*·\s*\S/.test(l));
  const floorUnresolved = (section(text, 'Visual floor') || '').split('\n').map((l) => l.trim()).filter((l) => /^- \[ \]/.test(l) && !/\bn\/a\b|not applicable/i.test(l));
  const m = text.match(/^## Stage (\d+)\s*·?\s*(.*)$/m);
  const stage = m ? { n: Number(m[1]), name: m[2].trim() } : null;
  const lock = (section(text, 'Lock') || '').split('\n').map((l) => l.trim()).filter((l) => /^- \[[ x]\]/i.test(l));
  const lockPending = lock.filter((l) => /^- \[ \]/.test(l) && !/skipped/i.test(l)).map((l) => l.replace(/^- \[ \]\s*/, ''));
  const skipped = lock.filter((l) => /skipped/i.test(l)).map((l) => l.replace(/^- \[[ x]\]\s*/i, ''));
  const axes = [];
  for (const l of (section(text, 'Independent reviewer score') || '').split('\n')) {
    const c = l.match(/^\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|/);
    if (!c || /^axis$/i.test(c[1]) || /^:?-{2,}/.test(c[1])) continue;
    const n = Number(c[2].replace(',', '.'));
    axes.push({ axis: c[1], score: c[2] !== '' && Number.isFinite(n) && n >= 1 && n <= 10 ? n : null });
  }
  const scores = axes.map((a) => a.score).filter((n) => n !== null);
  const verdict = (section(text, 'Reviewer verdict') || '').trim();
  // the checks in production/REVIEWER.md (Nov 30, 2026): [x] done and fine, [!] done and fails, [ ] not done
  const checks = (section(text, 'Reviewer checks') || '').split('\n').map((l) => l.trim()).filter((l) => /^- \[[ x!]\]/i.test(l));
  return {
    checksUndone: checks.filter((l) => l.startsWith('- [ ]')).map((l) => l.slice(6)),
    checksFailed: checks.filter((l) => l.startsWith('- [!]')).map((l) => l.slice(6)),
    whatISaw,
    closeupsPending,
    floorUnresolved,
    stage,
    lockPending,
    skipped,
    axes,
    average: scores.length ? Math.round((10 * scores.reduce((a, b) => a + b, 0)) / scores.length) / 10 : null,
    minimum: scores.length ? Math.min(...scores) : null,
    verdict,
  };
}

/** Does the reviewer's verdict ask for a fix? */
export const asksFix = (r) => /^fix/i.test((r.verdict || '').replace(/^[*_\s]+/, ''));

/**
 * The rounds with "Fix" in the stage since the last version the person saw. reports: [{ stage, fix,
 * t (the report's date), shown (date it reached the person, or null) }] from the reports in the piece's output/.
 */
export function rounds(reports, stage) {
  const ofStage = reports.filter((i) => i.stage === stage);
  const since = Math.max(0, ...ofStage.filter((i) => i.shown).map((i) => i.shown));
  return ofStage.filter((i) => i.fix && i.t > since).length;
}

/** What's still pending in a version that goes through on the round cap, in one line for the Montage note. */
export function capPending(r) {
  const p = [];
  const low = r.axes.filter((a) => a.score !== null && a.score < MIN_SCORE);
  if (low.length) p.push(`axes under ${MIN_SCORE}: ${low.map((a) => `${a.axis} (${a.score})`).join(', ')}`);
  if (r.checksFailed?.length) p.push(`failing: ${r.checksFailed.map((c) => c.slice(0, 70)).join(' · ')}`);
  return p.join(' · ');
}

/**
 * What keeps the version from being published (empty = it passes). showLow: the person decided to see it with an axis under 8;
 * cap: ROUND_CAP rounds with "Fix" have gone by and this one is shown with what's pending written down (same scope).
 * noReviewer: the person decided this working version doesn't go through the independent reviewer (the creator, Dec 8, 2026).
 * It skips the stage, the score and the verdict; NEVER "What I saw", the close-ups or the visual floor.
 */
export function missing(r, { showLow = false, cap = false, noReviewer = false } = {}) {
  showLow = showLow || cap;
  const f = [];
  if (!r.whatISaw) f.push('"## What I saw" isn\'t written (what you looked at, what you found and what you fixed)');
  if (r.closeupsPending?.length) f.push(`${r.closeupsPending.length} close-up(s) in "## Close-ups" not looked at: open each closeup-NN.jpg at full size, tick it [x] and write what you saw after the last "·"`);
  if (r.floorUnresolved.length) f.push(`${r.floorUnresolved.length} unresolved "## Visual floor" line(s) (tick them [x] after looking, or "n/a" and why)`);
  if (noReviewer) return f;
  if (!r.stage) {
    f.push('the stage is missing: run review.py again with --stage N (the /creator-reel stage this version closes)');
    return f;
  }
  for (const c of r.lockPending) f.push(`stage ${r.stage.n} lock: ${c}`);
  if (!r.axes.length || r.axes.some((a) => a.score === null))
    f.push('the independent reviewer\'s score is missing: run the reel-reviewer agent on this report (it fills the 1-to-10 table)');
  else if (!showLow && r.minimum < MIN_SCORE)
    f.push(`axes under ${MIN_SCORE}: ${r.axes.filter((a) => a.score < MIN_SCORE).map((a) => `${a.axis} (${a.score})`).join(', ')}. Fix it and review again; only if the person decides to see it as is, --show-low "what they said"`);
  if (r.checksUndone?.length)
    f.push(`the reviewer didn't do ${r.checksUndone.length} check(s) from production/REVIEWER.md: mark them [x] or [!] with their proof`);
  if (r.checksFailed?.length && !showLow)
    f.push(`failing checks: ${r.checksFailed.map((c) => c.slice(0, 90)).join(' · ')}`);
  if (!r.verdict) f.push('the independent reviewer\'s verdict is missing (show or fix, and the 3 worst problems)');
  return f;
}
