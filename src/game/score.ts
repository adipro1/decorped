// Scoring: turns a game state into a GameResult for the end screen, share text and stats.
import type { GameResult, GameState, Puzzle } from '../shared/types';

export function resultFor(state: GameState, puzzle: Puzzle): GameResult {
  return {
    puzzleNumber: state.puzzleNumber,
    meaningCorrect: state.meaningGuess === puzzle.correctMeaning,
    companySolved: state.companyGuesses.includes(puzzle.companyId),
    guessesUsed: state.companyGuesses.length,
  };
}
