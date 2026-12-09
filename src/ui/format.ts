// Pure display helpers for the UI: hidden-name masking, countdown text and short labels for company facts.
import { LAUNCH_DATE } from '../shared/types';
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

/** Milliseconds from `now` until the next local midnight, when the next puzzle starts. */
export function msUntilNextPuzzle(now: Date): number {
  const midnight = new Date(now);
  midnight.setHours(24, 0, 0, 0);
  return midnight.getTime() - now.getTime();
}

/** Milliseconds from `now` until launch day starts (local midnight); 0 or less once it has. */
export function msUntilLaunch(now: Date): number {
  const start = new Date(LAUNCH_DATE.year, LAUNCH_DATE.month - 1, LAUNCH_DATE.day);
  return start.getTime() - now.getTime();
}

/** "Thursday 10 December": launch day in words. */
export function launchDayLabel(): string {
  const day = new Date(LAUNCH_DATE.year, LAUNCH_DATE.month - 1, LAUNCH_DATE.day);
  return day.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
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
  2: '1k–10k',
  3: '10k–50k',
  4: '50k–100k',
  5: '100k–500k',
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
