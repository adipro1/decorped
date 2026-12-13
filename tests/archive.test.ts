import { describe, expect, it } from 'vitest';
import {
  archiveWeek,
  practiceFromQuery,
  puzzleDate,
  weekHasStarted,
  weekOf,
} from '../src/game/archive';
import type { GameResult } from '../src/shared/types';

const won = (n: number, guesses: number): GameResult => ({
  puzzleNumber: n,
  companySolved: true,
  guessesUsed: guesses,
  meaningCorrect: true,
});

describe('archive', () => {
  it('dates puzzles from launch day', () => {
    expect(puzzleDate(1)).toEqual({ year: 2026, month: 12, day: 10, weekday: 4 });
    expect(puzzleDate(7)).toEqual({ year: 2026, month: 12, day: 16, weekday: 3 });
    expect(puzzleDate(23)).toEqual({ year: 2027, month: 1, day: 1, weekday: 5 });
  });

  it('groups puzzles into weeks of seven from launch', () => {
    expect([1, 7, 8, 14, 15].map(weekOf)).toEqual([0, 0, 1, 1, 2]);
    expect(weekOf(0)).toBe(0);
  });

  it('marks each day of a week', () => {
    const results: Record<number, GameResult> = {
      1: won(1, 3),
      2: { ...won(2, 6), companySolved: false },
    };
    const days = archiveWeek(0, 5, (n) => results[n]);
    expect(days.map((d) => d.status)).toEqual([
      'found',
      'missed',
      'unplayed',
      'unplayed',
      'unplayed',
      'future',
      'future',
    ]);
    expect(days[0]?.guesses).toBe(3);
    expect(days.filter((d) => d.isToday).map((d) => d.puzzleNumber)).toEqual([5]);
  });

  it('ignores results for puzzles that are not out yet', () => {
    const days = archiveWeek(0, 2, () => won(9, 1));
    expect(days[2]?.status).toBe('future');
  });

  it('knows which weeks have started', () => {
    expect(weekHasStarted(0, 1)).toBe(true);
    expect(weekHasStarted(1, 7)).toBe(false);
    expect(weekHasStarted(1, 8)).toBe(true);
    expect(weekHasStarted(-1, 30)).toBe(false);
  });

  it('reads ?puzzle= links only for past puzzles', () => {
    expect(practiceFromQuery('?puzzle=3', 5)).toBe(3);
    expect(practiceFromQuery('?puzzle=5', 5)).toBeNull();
    expect(practiceFromQuery('?puzzle=9', 5)).toBeNull();
    expect(practiceFromQuery('?puzzle=0', 5)).toBeNull();
    expect(practiceFromQuery('?puzzle=2.5', 5)).toBeNull();
    expect(practiceFromQuery('', 5)).toBeNull();
  });

  it('treats days after the last puzzle as not out yet', () => {
    const days = archiveWeek(1, 12, (n) => (n === 10 ? won(10, 2) : undefined), 10);
    expect(days.map((d) => d.status)).toEqual([
      'unplayed',
      'unplayed',
      'found',
      'future',
      'future',
      'future',
      'future',
    ]);
  });

  it('does not open practice links past the last puzzle', () => {
    expect(practiceFromQuery('?puzzle=10', 13, 10)).toBe(10);
    expect(practiceFromQuery('?puzzle=11', 13, 10)).toBeNull();
  });
});
