import { describe, expect, it } from 'vitest';
import { releasedPuzzles, rootBuild } from '../src/game/release';
import { validatePuzzles } from '../scripts/content-rules';
import { companies, makePuzzle } from './fixtures';

const numbered = (flags: boolean[]) =>
  flags.map((verified, i) =>
    makePuzzle({ number: i + 1, verified, quote: `Quote number ${i + 1}.` }),
  );

describe('releasedPuzzles', () => {
  it('releases every puzzle when all are verified', () => {
    expect(releasedPuzzles(numbered([true, true, true]))).toHaveLength(3);
  });

  it('stops at the first unverified puzzle, holding back later verified ones', () => {
    const released = releasedPuzzles(numbered([true, true, false, true]));
    expect(released.map((p) => p.number)).toEqual([1, 2]);
  });

  it('releases nothing when puzzle #1 is unverified', () => {
    expect(releasedPuzzles(numbered([false, true]))).toEqual([]);
  });

  it('holds back a verified puzzle whose quote is still a placeholder', () => {
    const list = [makePuzzle({ number: 1, quote: 'PLACEHOLDER: paste a real quote here' })];
    expect(releasedPuzzles(list)).toEqual([]);
  });
});

describe('production content check', () => {
  it('allows unverified puzzles as long as something can be released', () => {
    expect(validatePuzzles(numbered([true, false]), companies, { production: true })).toEqual([]);
  });

  it('fails when nothing can be released', () => {
    const errors = validatePuzzles(numbered([false]), companies, { production: true });
    expect(errors).toHaveLength(1);
    expect(errors[0]).toMatch(/Nothing to release/);
  });
});

describe('rootBuild', () => {
  it('uses the public build once puzzle #1 is released', () => {
    expect(rootBuild(numbered([true, false]))).toBe('build');
  });

  it('falls back to the demo build while nothing can be released', () => {
    expect(rootBuild(numbered([false, true]))).toBe('build:demo');
  });
});
