// Reveal steps: the first excerpt of the original announcement shows when round 2 starts, and one more after each miss.
import type { GameState, Puzzle } from '../shared/types';
import { missCount } from './state';

/** The reveal steps the player can see right now (all of them once the game is over). */
export function visibleRevealSteps(state: GameState, puzzle: Puzzle): string[] {
  if (state.phase === 'done') return [...puzzle.revealSteps];
  if (state.phase === 'meaning') return [];
  return puzzle.revealSteps.slice(0, missCount(state, puzzle) + 1);
}
