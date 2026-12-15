// Loads puzzles and companies from content/*.json.
import type { Company, Puzzle } from '../shared/types';
import puzzlesJson from '../../content/puzzles.json';
import companiesJson from '../../content/companies.json';
import { releasedPuzzles } from './release';

// The JSON shape is checked by scripts/validate-content.ts, so these casts are safe.
export const ALL_PUZZLES: readonly Puzzle[] = puzzlesJson as Puzzle[];

/**
 * The puzzles this build plays. The public site gets only released (verified) puzzles; the preview
 * build and the dev server get every puzzle, unverified ones included, so you can test them first.
 */
export const PUZZLES: readonly Puzzle[] =
  __DEMO_CONTENT__ || import.meta.env.DEV ? ALL_PUZZLES : releasedPuzzles(ALL_PUZZLES);
export const COMPANIES: readonly Company[] = companiesJson as Company[];

/** True when the site is running with unverified puzzles (a demo build, or the dev server). */
export const IS_DEMO_CONTENT: boolean = __DEMO_CONTENT__ || PUZZLES.some((p) => !p.verified);

/** The admin panel (any puzzle, random puzzle, restart, reset) is in dev and demo builds only. */
export const ADMIN_TOOLS: boolean = import.meta.env.DEV || __DEMO_CONTENT__;

export function companyById(id: string): Company {
  const company = COMPANIES.find((c) => c.id === id);
  if (!company) throw new Error(`Unknown company id "${id}"`);
  return company;
}
