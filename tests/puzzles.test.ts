import { describe, expect, it } from 'vitest';
import { puzzleFromList, puzzleFor } from '../src/game/puzzles';
import { PUZZLES } from '../src/game/content';
import { makePuzzle } from './fixtures';

const list = [makePuzzle({ number: 1 }), makePuzzle({ number: 2 }), makePuzzle({ number: 3 })];

describe('puzzleFor', () => {
  it('picks puzzles in order', () => {
    expect(puzzleFromList(list, 1).number).toBe(1);
    expect(puzzleFromList(list, 3).number).toBe(3);
  });

  it('loops when puzzles run out', () => {
    expect(puzzleFromList(list, 4).number).toBe(1);
    expect(puzzleFromList(list, 8).number).toBe(2);
  });

  it('treats numbers below 1 as puzzle 1', () => {
    expect(puzzleFromList(list, 0).number).toBe(1);
    expect(puzzleFromList(list, -5).number).toBe(1);
  });

  it('throws when there are no puzzles', () => {
    expect(() => puzzleFromList([], 1)).toThrow();
  });

  it('uses content/puzzles.json', () => {
    expect(puzzleFor(1)).toBe(PUZZLES[0]);
    expect(puzzleFor(PUZZLES.length + 1)).toBe(PUZZLES[0]);
  });
});
