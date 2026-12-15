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
