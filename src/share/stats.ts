// Stats and streaks in localStorage: one GameResult per puzzle number, plus the saved game in progress.
import type { GameResult, GameState } from '../shared/types';
import { readJson, writeJson } from './storage';
import type { KeyValueStore } from './storage';

export interface Stats {
  played: number;
  /** Games where the company was found. */
  wins: number;
  meaningCorrect: number;
  currentStreak: number;
  maxStreak: number;
  /** guessDistribution[n - 1] = wins in n guesses. */
  guessDistribution: number[];
}

type ResultsByPuzzle = Record<string, GameResult>;

export function loadResults(store: KeyValueStore | null): ResultsByPuzzle {
  return readJson<ResultsByPuzzle>(store, 'results') ?? {};
}

/** Records a finished game. Recording the same puzzle again keeps the first result. */
export function recordResult(store: KeyValueStore | null, result: GameResult): void {
  const results = loadResults(store);
  if (results[result.puzzleNumber]) return;
  writeJson(store, 'results', { ...results, [result.puzzleNumber]: result });
}

/**
 * Pure: computes stats. A streak counts consecutive puzzle numbers where the company was found.
 * The current streak survives until today's puzzle is played (it is still alive if only yesterday is won).
 */
export function computeStats(results: ResultsByPuzzle, todayNumber: number): Stats {
  const all = Object.values(results);
  const won = (n: number): boolean => results[n]?.companySolved === true;
  const guessDistribution = [0, 0, 0, 0, 0, 0];
  for (const r of all) {
    if (r.companySolved && r.guessesUsed >= 1 && r.guessesUsed <= 6) {
      guessDistribution[r.guessesUsed - 1] = (guessDistribution[r.guessesUsed - 1] ?? 0) + 1;
    }
  }

  let currentStreak = 0;
  let day = results[todayNumber] ? todayNumber : todayNumber - 1;
  while (won(day)) {
    currentStreak++;
    day--;
  }

  let maxStreak = 0;
  let run = 0;
  const numbers = all.map((r) => r.puzzleNumber).sort((a, b) => a - b);
  let lastWon: number | null = null;
  for (const n of numbers) {
    if (won(n)) {
      run = lastWon === n - 1 ? run + 1 : 1;
      lastWon = n;
    } else {
      run = 0;
      lastWon = null;
    }
    maxStreak = Math.max(maxStreak, run);
  }

  return {
    played: all.length,
    wins: all.filter((r) => r.companySolved).length,
    meaningCorrect: all.filter((r) => r.meaningCorrect).length,
    currentStreak,
    maxStreak,
    guessDistribution,
  };
}

export function loadGame(store: KeyValueStore | null, puzzleNumber: number): GameState | null {
  return readJson<GameState>(store, `game:${puzzleNumber}`);
}

/** Demo builds only: forgets one puzzle's saved game and result so it can be played again. */
export function forgetGame(store: KeyValueStore | null, puzzleNumber: number): void {
  const kept = Object.entries(loadResults(store)).filter(([n]) => Number(n) !== puzzleNumber);
  writeJson(store, 'results', Object.fromEntries(kept));
  writeJson(store, `game:${puzzleNumber}`, null);
}

export function saveGame(store: KeyValueStore | null, state: GameState): void {
  writeJson(store, `game:${state.puzzleNumber}`, state);
}
