import { describe, expect, it } from 'vitest';
import type { GameResult, GameState } from '../src/shared/types';
import {
  PRACTICE_EVENT,
  countUrl,
  counterUrl,
  eventsFor,
  freshEnd,
  parseCount,
  puzzleEvents,
  summarize,
} from '../src/share/analytics';

const state = (phase: GameState['phase'], guesses: string[] = []): GameState => ({
  puzzleNumber: 4,
  phase,
  meaningGuess: phase === 'meaning' ? null : 1,
  companyGuesses: guesses,
});
const result = (
  meaningCorrect: boolean,
  companySolved: boolean,
  guessesUsed: number,
): GameResult => ({
  puzzleNumber: 4,
  meaningCorrect,
  companySolved,
  guessesUsed,
});

describe('eventsFor', () => {
  it('counts the round 1 answer of a daily game', () => {
    expect(eventsFor(state('meaning'), state('company'), result(true, false, 0), true)).toEqual([
      'p4-meaning-right',
    ]);
    expect(eventsFor(state('meaning'), state('company'), result(false, false, 0), true)).toEqual([
      'p4-meaning-wrong',
    ]);
  });

  it('counts a solved game with its number of guesses, and a failed one', () => {
    const won = eventsFor(
      state('company', ['a', 'b']),
      state('done', ['a', 'b', 'c']),
      result(true, true, 3),
      true,
    );
    expect(won).toEqual(['p4-solved-3']);
    const lost = eventsFor(state('company'), state('done'), result(true, false, 6), true);
    expect(lost).toEqual(['p4-failed']);
  });

  it('counts nothing for a guess that does not end the game', () => {
    expect(
      eventsFor(state('company'), state('company', ['a']), result(true, false, 1), true),
    ).toEqual([]);
  });

  it('counts a practice game once, when it ends', () => {
    expect(eventsFor(state('meaning'), state('company'), result(true, false, 0), false)).toEqual(
      [],
    );
    expect(eventsFor(state('company'), state('done'), result(true, true, 2), false)).toEqual([
      PRACTICE_EVENT,
    ]);
  });
});

describe('puzzleEvents', () => {
  it('names one event per number of guesses', () => {
    const names = puzzleEvents(12);
    expect(names.solved).toHaveLength(6);
    expect(names.solved[0]).toBe('p12-solved-1');
    expect(names.failed).toBe('p12-failed');
  });
});

describe('addresses', () => {
  it('builds a count address for an event and for a visit', () => {
    expect(countUrl('p1-failed', true)).toBe(
      'https://decorped.goatcounter.com/count?p=p1-failed&e=true',
    );
    expect(countUrl('/', false, 'https://example.com/')).toBe(
      'https://decorped.goatcounter.com/count?p=%2F&r=https%3A%2F%2Fexample.com%2F',
    );
  });

  it('builds a counter address, with an optional start date', () => {
    expect(counterUrl('/')).toBe('https://decorped.goatcounter.com/counter/%2F.json');
    expect(counterUrl('share', '2026-12-16')).toBe(
      'https://decorped.goatcounter.com/counter/share.json?start=2026-12-16',
    );
  });
});

describe('freshEnd', () => {
  it('is a far-future date that changes every 10 minutes', () => {
    const at = (iso: string): string => freshEnd(new Date(iso));
    expect(at('2026-12-16T17:00:00Z')).toMatch(/^2[1-9]\d\d-\d\d-\d\d$/);
    expect(at('2026-12-16T17:00:00Z')).toBe(at('2026-12-16T17:09:59Z'));
    expect(at('2026-12-16T17:10:00Z')).not.toBe(at('2026-12-16T17:09:59Z'));
  });

  it('goes in the counter address', () => {
    expect(counterUrl('/', 'week', '2100-01-02')).toBe(
      'https://decorped.goatcounter.com/counter/%2F.json?start=week&end=2100-01-02',
    );
  });
});

describe('parseCount', () => {
  it('reads counts written for people', () => {
    expect(parseCount('1,234')).toBe(1234);
    expect(parseCount('12 345')).toBe(12345);
    expect(parseCount('0')).toBe(0);
    expect(parseCount(7)).toBe(7);
  });

  it('treats anything else as 0', () => {
    expect(parseCount(undefined)).toBe(0);
    expect(parseCount('')).toBe(0);
    expect(parseCount(Number.NaN)).toBe(0);
  });
});

describe('summarize', () => {
  it('works out the rates and the average', () => {
    const s = summarize({ right: 3, wrong: 1, solved: [1, 0, 2, 0, 0, 0], failed: 1 });
    expect(s).toEqual({
      played: 4,
      meaningRight: 75,
      finished: 4,
      solved: 3,
      solveRate: 75,
      averageGuesses: 2.3,
    });
  });

  it('has no rates before anyone played', () => {
    const s = summarize({ right: 0, wrong: 0, solved: [0, 0, 0, 0, 0, 0], failed: 0 });
    expect(s.meaningRight).toBeNull();
    expect(s.solveRate).toBeNull();
    expect(s.averageGuesses).toBeNull();
  });
});
