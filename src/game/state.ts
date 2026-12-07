// Game state machine: round 1 (meaning) → round 2 (company, up to 6 guesses) → done. Pure functions only.
import { MAX_COMPANY_GUESSES } from '../shared/types';
import type { GameState, Puzzle } from '../shared/types';

export function newGame(puzzleNumber: number): GameState {
  return { puzzleNumber, phase: 'meaning', meaningGuess: null, companyGuesses: [] };
}

/** Round 1: one try. Moves to round 2 whether right or wrong. */
export function answerMeaning(state: GameState, puzzle: Puzzle, optionIndex: number): GameState {
  if (state.phase !== 'meaning') return state;
  if (
    !Number.isInteger(optionIndex) ||
    optionIndex < 0 ||
    optionIndex >= puzzle.meaningOptions.length
  ) {
    throw new RangeError(`Meaning option ${optionIndex} does not exist`);
  }
  return { ...state, phase: 'company', meaningGuess: optionIndex };
}

/** Round 2: adds a guess. Repeated guesses are ignored. Ends on a correct guess or the 6th miss. */
export function guessCompany(state: GameState, puzzle: Puzzle, companyId: string): GameState {
  if (state.phase !== 'company') return state;
  if (state.companyGuesses.includes(companyId)) return state;
  const companyGuesses = [...state.companyGuesses, companyId];
  const finished = companyId === puzzle.companyId || companyGuesses.length >= MAX_COMPANY_GUESSES;
  return { ...state, companyGuesses, phase: finished ? 'done' : 'company' };
}

/** Number of wrong company guesses so far. */
export function missCount(state: GameState, puzzle: Puzzle): number {
  return state.companyGuesses.filter((id) => id !== puzzle.companyId).length;
}
