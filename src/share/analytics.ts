// Anonymous counts on GoatCounter (no cookies, nothing about the player): visits and game events from the public site, read back by the preview's dashboard.
import type { GameResult, GameState } from '../shared/types';
import { MAX_COMPANY_GUESSES } from '../shared/types';

/** Our GoatCounter site. If the account was made under another code, change it here. */
export const GOATCOUNTER = 'https://decorped.goatcounter.com';

/** Only the public site counts. The preview, demo builds and the dev server never send anything. */
export const COUNTING: boolean = !__DEMO_CONTENT__ && !import.meta.env.DEV;

/** The event names for one daily puzzle. */
export interface PuzzleEvents {
  right: string;
  wrong: string;
  /** solved[0] = found in 1 guess … solved[5] = found in 6. */
  solved: string[];
  failed: string;
}

export function puzzleEvents(n: number): PuzzleEvents {
  return {
    right: `p${n}-meaning-right`,
    wrong: `p${n}-meaning-wrong`,
    solved: Array.from({ length: MAX_COMPANY_GUESSES }, (_v, i) => `p${n}-solved-${i + 1}`),
    failed: `p${n}-failed`,
  };
}

export const PRACTICE_EVENT = 'practice-finished';
export const SHARE_EVENT = 'share';

/**
 * The events one move produces: round 1 answered, or the game finished.
 * Daily games are counted per puzzle; a finished practice game is one event for all puzzles.
 */
export function eventsFor(
  prev: GameState,
  next: GameState,
  result: GameResult,
  daily: boolean,
): string[] {
  const names = puzzleEvents(next.puzzleNumber);
  const out: string[] = [];
  if (daily && prev.phase === 'meaning' && next.phase !== 'meaning') {
    out.push(result.meaningCorrect ? names.right : names.wrong);
  }
  if (prev.phase !== 'done' && next.phase === 'done') {
    if (!daily) out.push(PRACTICE_EVENT);
    else if (result.companySolved) out.push(names.solved[result.guessesUsed - 1] ?? names.failed);
    else out.push(names.failed);
  }
  return out;
}

/** The address that counts one visit (path "/") or one event. */
export function countUrl(path: string, event: boolean, referrer = '', rnd = ''): string {
  const q = new URLSearchParams({ p: path });
  if (event) q.set('e', 'true');
  if (referrer) q.set('r', referrer);
  if (rnd) q.set('rnd', rnd);
  return `${GOATCOUNTER}/count?${q.toString()}`;
}

/**
 * The address of the public count for one path ("/" = visits to the game), optionally since a date.
 * `end` is a far-future date: it changes nothing in the count, but GoatCounter keeps each address's
 * answer for hours, so a new `end` (see freshEnd) asks it for today's numbers.
 */
export function counterUrl(path: string, since?: string, end?: string): string {
  const q = new URLSearchParams();
  if (since) q.set('start', since);
  if (end) q.set('end', end);
  const query = q.toString();
  return `${GOATCOUNTER}/counter/${encodeURIComponent(path)}.json${query ? `?${query}` : ''}`;
}

/** How long the dashboard's numbers may be old, at most. */
export const FRESH_MINUTES = 10;

/** A far-future end date that changes every FRESH_MINUTES: a new address, so a fresh count. */
export function freshEnd(now: Date): string {
  const slot = Math.floor(now.getTime() / (FRESH_MINUTES * 60_000)) % 50_000;
  const day = new Date(Date.UTC(2100, 0, 1) + slot * 86_400_000);
  return day.toISOString().slice(0, 10);
}

/** GoatCounter writes counts for people ("1,234", or with a thin space): keep the digits. */
export function parseCount(value: unknown): number {
  if (typeof value === 'number') return Number.isFinite(value) ? Math.max(0, Math.round(value)) : 0;
  if (typeof value !== 'string') return 0;
  const digits = value.replace(/\D/g, '');
  return digits === '' ? 0 : Number(digits);
}

/** The counts for one puzzle, as read back from GoatCounter. */
export interface PuzzleCounts {
  right: number;
  wrong: number;
  /** solved[0] = found in 1 guess … */
  solved: number[];
  failed: number;
}

export interface PuzzleSummary {
  /** Players who answered round 1. */
  played: number;
  /** Share of them who got the meaning right, 0–100, or null before anyone played. */
  meaningRight: number | null;
  finished: number;
  solved: number;
  /** Share of finished games where the company was found, 0–100, or null. */
  solveRate: number | null;
  /** Average guesses in solved games, or null. */
  averageGuesses: number | null;
}

const percent = (part: number, whole: number): number | null =>
  whole === 0 ? null : Math.round((part / whole) * 100);

export function summarize(c: PuzzleCounts): PuzzleSummary {
  const played = c.right + c.wrong;
  const solved = c.solved.reduce((a, b) => a + b, 0);
  const finished = solved + c.failed;
  const guessTotal = c.solved.reduce((sum, count, i) => sum + count * (i + 1), 0);
  return {
    played,
    meaningRight: percent(c.right, played),
    finished,
    solved,
    solveRate: percent(solved, finished),
    averageGuesses: solved === 0 ? null : Math.round((guessTotal / solved) * 10) / 10,
  };
}

/** Sends one count, on the public site only. Bots driven by test tools (navigator.webdriver) are skipped. */
export function send(path: string, event: boolean): void {
  if (!COUNTING || typeof navigator === 'undefined' || navigator.webdriver) return;
  const referrer = event ? '' : document.referrer;
  const url = countUrl(path, event, referrer, Math.random().toString(36).slice(2));
  fetch(url, { mode: 'no-cors', credentials: 'omit', keepalive: true }).catch(() => {
    // Counting is best effort: a blocker or a lost connection must never break the game.
  });
}
