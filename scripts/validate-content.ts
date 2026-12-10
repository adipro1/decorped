// Content checker (npm run validate): exits with an error if content/*.json breaks a content rule.
// Usage: tsx scripts/validate-content.ts [--production] [--demo]   (DEMO_CONTENT=1 is the same as --demo)
import { readFileSync } from 'node:fs';
import type { Company, Puzzle } from '../src/shared/types';
import { validateCompanies, validatePuzzles } from './content-rules';

const args = process.argv.slice(2);
const demo = args.includes('--demo') || process.env.DEMO_CONTENT === '1';
const production = args.includes('--production') && !demo;

function load<T>(file: string): T {
  return JSON.parse(readFileSync(new URL(`../content/${file}`, import.meta.url), 'utf8')) as T;
}

const companies = load<Company[]>('companies.json');
const puzzles = load<Puzzle[]>('puzzles.json');

const errors = [
  ...validateCompanies(companies),
  ...validatePuzzles(puzzles, companies, { production }),
];

const mode = production
  ? 'production'
  : demo
    ? 'demo (unverified puzzles allowed)'
    : 'development (unverified puzzles allowed)';
if (errors.length > 0) {
  console.error(`✗ Content check failed [${mode}]:`);
  for (const e of errors) console.error(`  - ${e}`);
  if (production) {
    console.error(
      '\nProduction builds need every puzzle verified. For a demo build use: npm run build:demo',
    );
  }
  process.exitCode = 1;
} else {
  const unverified = puzzles.filter((p) => !p.verified).length;
  console.log(
    `✓ Content OK [${mode}]: ${puzzles.length} puzzles (${unverified} unverified), ${companies.length} companies.`,
  );
}
