// Autocomplete search over company names and aliases, case- and accent-insensitive.
import type { Company, SearchCompanies } from '../shared/types';
import { COMPANIES } from './content';

/** Lowercases, strips accents (é → e) and collapses spaces and punctuation. */
export function normalize(text: string): string {
  return text
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .replace(/[^\p{Letter}\p{Number}]+/gu, ' ')
    .trim();
}

/** 0 = starts with the query, 1 = a word starts with it, 2 = contains it, null = no match. */
function rank(candidate: string, query: string): number | null {
  const text = normalize(candidate);
  if (text.startsWith(query)) return 0;
  if (text.split(' ').some((word) => word.startsWith(query))) return 1;
  if (text.includes(query)) return 2;
  return null;
}

/** How well a company matches: a name match beats an alias match of the same kind. Lower is better. */
function score(company: Company, q: string): number | null {
  const scores: number[] = [];
  const byName = rank(company.name, q);
  if (byName !== null) scores.push(byName * 2);
  for (const alias of company.aliases) {
    const byAlias = rank(alias, q);
    if (byAlias !== null) scores.push(byAlias * 2 + 1);
  }
  return scores.length > 0 ? Math.min(...scores) : null;
}

/** Pure version: searches any list. Best matches first (names before aliases), then alphabetical. */
export function searchCompanyList(list: readonly Company[], query: string): Company[] {
  const q = normalize(query);
  if (q === '') return [];
  const scored: { company: Company; score: number }[] = [];
  for (const company of list) {
    const s = score(company, q);
    if (s !== null) scored.push({ company, score: s });
  }
  return scored
    .sort((a, b) => a.score - b.score || a.company.name.localeCompare(b.company.name))
    .map((s) => s.company);
}

export const searchCompanies: SearchCompanies = (query) => searchCompanyList(COMPANIES, query);

/**
 * The alias that made a company match, when its name doesn't (so "steam" can show "Valve (Steam)").
 * Null when the name itself matches or nothing does.
 */
export function matchedAlias(company: Company, query: string): string | null {
  const q = normalize(query);
  if (q === '' || rank(company.name, q) !== null) return null;
  let best: { alias: string; r: number } | null = null;
  for (const alias of company.aliases) {
    const r = rank(alias, q);
    if (r !== null && (best === null || r < best.r)) best = { alias, r };
  }
  return best?.alias ?? null;
}

/** True when the query is exactly the company's name or one of its aliases. */
export function isExactMatch(company: Company, query: string): boolean {
  const q = normalize(query);
  return q !== '' && [company.name, ...company.aliases].some((name) => normalize(name) === q);
}
