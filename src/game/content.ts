// Loads puzzles and companies from content/*.json; example companies are included only in dev and demo builds.
import type { Company, Puzzle } from '../shared/types';
import puzzlesJson from '../../content/puzzles.json';
import companiesJson from '../../content/companies.json';
import exampleCompaniesJson from '../../content/companies.example.json';

// The JSON shape is checked by scripts/validate-content.ts, so these casts are safe.
const realCompanies = companiesJson as Company[];
const exampleCompanies = exampleCompaniesJson as Company[];

const includeExamples = import.meta.env.DEV || __DEMO_CONTENT__;

export const PUZZLES: readonly Puzzle[] = puzzlesJson as Puzzle[];
export const COMPANIES: readonly Company[] = includeExamples
  ? [...realCompanies, ...exampleCompanies]
  : realCompanies;

/** True when the site is running with placeholder or unverified puzzles. */
export const IS_DEMO_CONTENT: boolean = __DEMO_CONTENT__ || PUZZLES.some((p) => !p.verified);

export function companyById(id: string): Company {
  const company = COMPANIES.find((c) => c.id === id);
  if (!company) throw new Error(`Unknown company id "${id}"`);
  return company;
}
