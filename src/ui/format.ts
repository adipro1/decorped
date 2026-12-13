// Pure display helpers for the UI: hidden-name masking, countdown text and short labels for company facts.
import type { Comparison, EmployeesBand, Industry } from '../shared/types';

export interface TextPart {
  text: string;
  /** True for a hidden name ("[COMPANY]" or "[PRODUCT]"); text is then "company" or "product". */
  hidden: boolean;
}

/** Splits a reveal step into plain text and hidden-name parts, so the UI never needs innerHTML. */
export function splitMasked(step: string): TextPart[] {
  const parts: TextPart[] = [];
  let last = 0;
  for (const match of step.matchAll(/\[(COMPANY|PRODUCT)\]/g)) {
    const index = match.index;
    if (index > last) parts.push({ text: step.slice(last, index), hidden: false });
    parts.push({ text: (match[1] ?? '').toLowerCase(), hidden: true });
    last = index + match[0].length;
  }
  if (last < step.length) parts.push({ text: step.slice(last), hidden: false });
  return parts;
}

/** A reveal step's parts, with the day's quote (which the player has already read) marked `seen`. */
export function splitClue(step: string, quote: string): (TextPart & { seen: boolean })[] {
  const at = quote ? step.indexOf(quote) : -1;
  const plain = (text: string): (TextPart & { seen: boolean })[] =>
    splitMasked(text).map((part) => ({ ...part, seen: false }));
  if (at < 0) return plain(step);
  return [
    ...plain(step.slice(0, at)),
    { text: quote, hidden: false, seen: true },
    ...plain(step.slice(at + quote.length)),
  ];
}

export type CluePart = TextPart & { seen: boolean; fresh: boolean };

/**
 * A reveal step's parts for display: the day's quote is marked `seen`, and text that wasn't in the
 * previous step is marked `fresh`. Each step normally contains the previous one, so the new text is
 * what was added before and after it; if it doesn't, the whole step counts as new.
 */
export function clueParts(step: string, previous: string | undefined, quote: string): CluePart[] {
  const at = previous ? step.indexOf(previous) : -1;
  const pieces: [string, boolean][] =
    previous && at >= 0
      ? [
          [step.slice(0, at), true],
          [previous, false],
          [step.slice(at + previous.length), true],
        ]
      : [[step, true]];
  return pieces
    .filter(([text]) => text !== '')
    .flatMap(([text, fresh]) => splitClue(text, quote).map((part) => ({ ...part, fresh })));
}

/** The text a reveal step adds to the previous one, as a screen reader should hear it. */
export function freshText(step: string, previous: string | undefined, quote: string): string {
  return clueParts(step, previous, quote)
    .filter((part) => part.fresh)
    .map((part) => (part.hidden ? `hidden ${part.text}` : part.text))
    .join('')
    .trim();
}

/** The site a source link points to, without "www.": "https://www.cnn.com/a/b" → "cnn.com". Empty if it isn't a URL. */
export function sourceSite(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, '');
  } catch {
    return '';
  }
}

/** A calendar date as "Sunday 13 December". */
export function longDate(date: { year: number; month: number; day: number }): string {
  return new Date(Date.UTC(date.year, date.month - 1, date.day)).toLocaleDateString('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    timeZone: 'UTC',
  });
}

/** Milliseconds from `now` until the next local midnight, when the next puzzle starts. */
export function msUntilNextPuzzle(now: Date): number {
  const midnight = new Date(now);
  midnight.setHours(24, 0, 0, 0);
  return midnight.getTime() - now.getTime();
}

/** 3_723_000 → "01:02:03". Negative values show as "00:00:00". */
export function formatCountdown(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000));
  const pad = (n: number): string => String(n).padStart(2, '0');
  return `${pad(Math.floor(total / 3600))}:${pad(Math.floor((total % 3600) / 60))}:${pad(total % 60)}`;
}

export const INDUSTRY_LABELS: Record<Industry, string> = {
  tech: 'Tech',
  'social-media': 'Social media',
  gaming: 'Gaming',
  entertainment: 'Entertainment',
  retail: 'Retail',
  'food-drink': 'Food & drink',
  fashion: 'Fashion',
  automotive: 'Cars',
  telecom: 'Telecom',
  finance: 'Finance',
  travel: 'Travel',
  health: 'Health',
};

/** Short employee-band labels that fit in a hint tile. */
export const BAND_SHORT: Record<EmployeesBand, string> = {
  1: '<1k',
  2: '1–10k',
  3: '10–50k',
  4: '50–100k',
  5: '100–500k',
  6: '500k+',
};

/** "JP" → "Japan" (falls back to the code if the browser has no names). */
export function countryName(code: string): string {
  try {
    const name = new Intl.DisplayNames(['en'], { type: 'region' }).of(code);
    return name === 'United States' ? 'USA' : name === 'United Kingdom' ? 'UK' : (name ?? code);
  } catch {
    return code;
  }
}

/** A country name to follow "based in": "the USA", "the Netherlands", "Japan". */
export function inCountry(code: string): string {
  return ['US', 'GB', 'NL'].includes(code) ? `the ${countryName(code)}` : countryName(code);
}

/** Hint colour of each tile in a guess row (industry, country, founded, size), as the board shows it. */
export type HintKind = 'match' | 'miss' | 'dir';

export function hintKinds(c: Comparison): HintKind[] {
  const same = (v: 'match' | 'miss'): HintKind => (v === 'match' ? 'match' : 'miss');
  const toward = (v: string): HintKind => (v === 'match' ? 'match' : 'dir');
  return [same(c.industry), same(c.country), toward(c.founded), toward(c.size)];
}

/** "1 game", "3 games": a count with its noun, singular only for exactly one. */
export function countOf(n: number, singular: string, plural = `${singular}s`): string {
  return `${n} ${n === 1 ? singular : plural}`;
}

/** Where long tile words may break with a hyphen on the narrowest phones (soft hyphens). */
const SOFT_BREAKS: Record<string, string> = {
  Entertainment: 'Enter\u00ADtainment',
  Switzerland: 'Switzer\u00ADland',
  Luxembourg: 'Luxem\u00ADbourg',
  Netherlands: 'Nether\u00ADlands',
};

/** A tile value with soft hyphens in its long words, so they break cleanly instead of anywhere. */
export function withSoftBreaks(value: string): string {
  return value
    .split(' ')
    .map((word) => SOFT_BREAKS[word] ?? word)
    .join(' ');
}

/** True when a tile value holds a word too long for a quarter of a phone screen ("Entertainment"). */
export function hasLongWord(value: string, limit = 9): boolean {
  return value.split(/\s+/).some((word) => word.length > limit);
}

/** True when a quote starts mid-sentence (lowercase first letter), so the UI shows a leading "…". */
export function startsMidSentence(quote: string): boolean {
  return /^\p{Ll}/u.test(quote.trim());
}

/**
 * True for a one-size-fits-all explanation such as "The company cut jobs.": no number and no name
 * after the first word. The end screen hides those, because the line above already says the meaning.
 */
export function isGenericExplanation(text: string): boolean {
  const words = text.trim().split(/\s+/).slice(1);
  return !/\d/.test(text) && !words.some((word) => /^\p{Lu}/u.test(word));
}

/** "Job cuts" → "job cuts", for use mid-sentence (keeps "AI" and other all-caps words as they are). */
export function midSentence(text: string): string {
  return /^\p{Lu}\p{Ll}/u.test(text) ? text.charAt(0).toLowerCase() + text.slice(1) : text;
}
