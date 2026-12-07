// Reveal steps: one more excerpt of the original announcement is shown after each wrong company guess.
import type { GameState, Puzzle } from '../shared/types';
import { missCount } from './state';

/** The reveal steps the player can see right now (all of them once the game is over). */
export function visibleRevealSteps(state: GameState, puzzle: Puzzle): string[] {
  if (state.phase === 'done') return [...puzzle.revealSteps];
  if (state.phase === 'meaning') return [];
  return puzzle.revealSteps.slice(0, missCount(state, puzzle));
}
