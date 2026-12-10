// Admin tools for development and demo builds: pick a random puzzle, open any puzzle from a link, skip round 1.
import type { GameState, Puzzle } from '../shared/types';
import { answerMeaning } from './state';

/**
 * A puzzle number from 1 to `count`, other than `current` when there is a choice. `random` returns a
 * number in [0, 1), like Math.random, which the caller passes in so tests can fix it.
 */
export function randomPuzzleNumber(count: number, current: number, random: number): number {
  if (count <= 1) return 1;
  // Pick among the other count - 1 numbers, then step over the current one.
  const pick = 1 + Math.min(count - 2, Math.floor(random * (count - 1)));
  return pick >= current ? pick + 1 : pick;
}

/**
 * Reads a `?puzzle=3` link in an admin build: any puzzle from 1 to `count`, future ones included.
 * Returns null for a missing or invalid number.
 */
export function anyPuzzleFromQuery(search: string, count: number): number | null {
  const raw = new URLSearchParams(search).get('puzzle');
  if (raw === null || !/^\d+$/.test(raw)) return null;
  const n = Number(raw);
  return n >= 1 && n <= count ? n : null;
}

/** Answers round 1 correctly, so a tester can go straight to round 2. Other phases stay as they are. */
export function skipMeaningRound(state: GameState, puzzle: Puzzle): GameState {
  return state.phase === 'meaning' ? answerMeaning(state, puzzle, puzzle.correctMeaning) : state;
}
