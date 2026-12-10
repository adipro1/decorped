import { describe, expect, it } from 'vitest';
import { anyPuzzleFromQuery, randomPuzzleNumber, skipMeaningRound } from '../src/game/admin';
import { newGame } from '../src/game/state';
import { makePuzzle } from './fixtures';

const PUZZLE = makePuzzle();

describe('admin tools', () => {
  it('picks a random puzzle other than the current one', () => {
    const picks = new Set<number>();
    for (let i = 0; i < 100; i++) picks.add(randomPuzzleNumber(5, 3, i / 100));
    expect([...picks].sort()).toEqual([1, 2, 4, 5]);
    expect(randomPuzzleNumber(5, 3, 0.9999)).toBe(5);
    expect(randomPuzzleNumber(1, 1, 0.5)).toBe(1);
    expect(randomPuzzleNumber(2, 2, 0.7)).toBe(1);
  });

  it('opens any existing puzzle from a link, future ones included', () => {
    expect(anyPuzzleFromQuery('?puzzle=9', 10)).toBe(9);
    expect(anyPuzzleFromQuery('?puzzle=11', 10)).toBeNull();
    expect(anyPuzzleFromQuery('?puzzle=0', 10)).toBeNull();
    expect(anyPuzzleFromQuery('?puzzle=x', 10)).toBeNull();
    expect(anyPuzzleFromQuery('', 10)).toBeNull();
  });

  it('skips round 1 with the right answer', () => {
    const skipped = skipMeaningRound(newGame(1), PUZZLE);
    expect(skipped.phase).toBe('company');
    expect(skipped.meaningGuess).toBe(PUZZLE.correctMeaning);
    expect(skipMeaningRound(skipped, PUZZLE)).toBe(skipped);
  });
});
