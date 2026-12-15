// The release boundary: which puzzles the public site shows.
import type { Puzzle } from '../shared/types';

/** Quote text that still marks a placeholder rather than a real quote. */
export const PLACEHOLDER_PREFIX = 'PLACEHOLDER';

const releasable = (p: Puzzle): boolean =>
  p.verified && !p.quote.trimStart().startsWith(PLACEHOLDER_PREFIX);

/**
 * The puzzles the public site may show: the run from puzzle #1 up to (not including) the first one
 * that isn't verified yet. Puzzle N is the puzzle of day N, so a later verified puzzle waits until
 * every puzzle before it is verified too; otherwise the days would shift.
 */
export function releasedPuzzles(list: readonly Puzzle[]): Puzzle[] {
  const firstHeldBack = list.findIndex((p) => !releasable(p));
  return list.slice(0, firstHeldBack === -1 ? list.length : firstHeldBack);
}

/**
 * Which build goes at the root of decorped.com: the public build once anything can be released;
 * until then the demo build (every puzzle, test banner), so the site keeps working while the first
 * puzzles are being checked.
 */
export function rootBuild(list: readonly Puzzle[]): 'build' | 'build:demo' {
  return releasedPuzzles(list).length > 0 ? 'build' : 'build:demo';
}
