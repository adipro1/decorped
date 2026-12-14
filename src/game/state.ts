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

/**
 * A saved game, or a new one when the save no longer fits the content (a puzzle or company
 * was removed since it was saved, or the save is damaged). Never throws.
 */
export function restoreGame(
  saved: unknown,
  puzzleNumber: number,
  puzzle: Puzzle,
  companyIds: readonly string[],
): GameState {
  const fresh = newGame(puzzleNumber);
  if (typeof saved !== 'object' || saved === null) return fresh;
  const s = saved as Partial<GameState>;
  const phases: unknown[] = ['meaning', 'company', 'done'];
  const meaningOk =
    s.meaningGuess === null ||
    (Number.isInteger(s.meaningGuess) &&
      (s.meaningGuess as number) >= 0 &&
      (s.meaningGuess as number) < puzzle.meaningOptions.length);
  const guessesOk =
    Array.isArray(s.companyGuesses) &&
    s.companyGuesses.length <= MAX_COMPANY_GUESSES &&
    s.companyGuesses.every((id) => typeof id === 'string' && companyIds.includes(id));
  if (s.puzzleNumber !== puzzleNumber || !phases.includes(s.phase) || !meaningOk || !guessesOk) {
    return fresh;
  }
  return {
    puzzleNumber,
    phase: s.phase as GameState['phase'],
    meaningGuess: s.meaningGuess ?? null,
    companyGuesses: [...(s.companyGuesses as string[])],
  };
}

/**
 * True when round 1 was answered but the player hasn't moved on from its answer yet, so the game
 * should show it again (e.g. after a reload). `unseenFor` is the puzzle whose answer was left unseen.
 */
export function meaningAnswerUnseen(state: GameState, unseenFor: number | null): boolean {
  return (
    unseenFor === state.puzzleNumber &&
    state.phase === 'company' &&
    state.companyGuesses.length === 0
  );
}
