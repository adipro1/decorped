// Builds everything the deploy publishes (npm run build:site): the site at the root of decorped.com
// and the preview at /preview/. Until puzzle #1 is verified, the root gets the demo build instead of
// the public one (see rootBuild in src/game/release.ts), so the deploy keeps working.
import { execSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import type { Puzzle } from '../src/shared/types';
import { rootBuild } from '../src/game/release';

const puzzles = JSON.parse(
  readFileSync(new URL('../content/puzzles.json', import.meta.url), 'utf8'),
) as Puzzle[];
const root = rootBuild(puzzles);
if (root === 'build:demo') {
  const note =
    'No puzzle is verified yet, so decorped.com gets the demo build (test banner, every puzzle) until puzzle #1 is verified.';
  console.warn(process.env.GITHUB_ACTIONS ? `::warning::${note}` : `⚠ ${note}`);
}
for (const script of [root, 'build:preview']) execSync(`npm run ${script}`, { stdio: 'inherit' });
