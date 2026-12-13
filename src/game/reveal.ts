// Reveal steps: the first excerpt of the original announcement shows when round 2 starts, and one more after each miss.
import type { GameState, Puzzle } from '../shared/types';
import { missCount } from './state';

/** The reveal steps the player can see right now (all of them once the game is over). */
export function visibleRevealSteps(state: GameState, puzzle: Puzzle): string[] {
  if (state.phase === 'done') return [...puzzle.revealSteps];
  if (state.phase === 'meaning') return [];
  return puzzle.revealSteps.slice(0, missCount(state, puzzle) + 1);
}

/** The answer's properties that can be given as extra hints, in the order they are given. */
export const EXTRA_HINTS = ['founded', 'industry', 'country'] as const;
export type ExtraHint = (typeof EXTRA_HINTS)[number];

/**
 * Extra hints once the article clues are used up: each further miss in round 2 names one more fact
 * about the answer (founding year, then industry, then country). Facts in `known` (a guess already
 * matched them on the board) are skipped, so every hint is news.
 */
export function extraHints(
  state: GameState,
  puzzle: Puzzle,
  known: ReadonlySet<ExtraHint> = new Set(),
): ExtraHint[] {
  if (state.phase !== 'company') return [];
  const beyond = missCount(state, puzzle) + 1 - puzzle.revealSteps.length;
  return EXTRA_HINTS.filter((h) => !known.has(h)).slice(0, Math.max(0, beyond));
}
