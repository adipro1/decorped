// Content checker (npm run validate): exits with an error if content/*.json breaks a content rule.
// Usage: tsx scripts/validate-content.ts [--production] [--demo]   (DEMO_CONTENT=1 is the same as --demo)
import { readFileSync } from 'node:fs';
import type { Company, Puzzle } from '../src/shared/types';
import { validateCompanies, validatePuzzles } from './content-rules';
import { releasedPuzzles } from '../src/game/release';
import { puzzleNumberFor } from '../src/game/puzzleNumber';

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
    console.error('\nThe live site keeps its last deploy until this is fixed.');
  }
  process.exitCode = 1;
} else {
  const unverified = puzzles.filter((p) => !p.verified).length;
  console.log(
    `✓ Content OK [${mode}]: ${puzzles.length} puzzles (${unverified} unverified), ${companies.length} companies.`,
  );
  if (production) {
    const released = releasedPuzzles(puzzles).length;
    const today = puzzleNumberFor(new Date());
    console.log(
      released === puzzles.length
        ? `  Released: all ${released} puzzles.`
        : `  Released: puzzles 1–${released}. Held back until verified: ${released + 1}–${puzzles.length}.`,
    );
    if (released < today) {
      const warning = `Today is puzzle #${today}, but only ${released} puzzles are verified: the live site shows "the last puzzle for now". Verify puzzle #${released + 1}.`;
      // On GitHub Actions this shows as a yellow warning on the run.
      console.warn(process.env.GITHUB_ACTIONS ? `::warning::${warning}` : `  ⚠ ${warning}`);
    }
  }
}
