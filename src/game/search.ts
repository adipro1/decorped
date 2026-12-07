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

/** Pure version: searches any list. Best matches first, then alphabetical. */
export function searchCompanyList(list: readonly Company[], query: string): Company[] {
  const q = normalize(query);
  if (q === '') return [];
  const scored: { company: Company; score: number }[] = [];
  for (const company of list) {
    const scores = [company.name, ...company.aliases]
      .map((name) => rank(name, q))
      .filter((s): s is number => s !== null);
    if (scores.length > 0) scored.push({ company, score: Math.min(...scores) });
  }
  return scored
    .sort((a, b) => a.score - b.score || a.company.name.localeCompare(b.company.name))
    .map((s) => s.company);
}

export const searchCompanies: SearchCompanies = (query) => searchCompanyList(COMPANIES, query);
