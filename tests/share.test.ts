import { describe, expect, it } from 'vitest';
import { shareText } from '../src/share/shareText';
import {
  computeStats,
  forgetGame,
  loadGame,
  loadPracticeResults,
  loadResults,
  recordPracticeResult,
  recordResult,
  saveGame,
} from '../src/share/stats';
import type { KeyValueStore } from '../src/share/storage';
import type { GameResult } from '../src/shared/types';

function memoryStore(): KeyValueStore {
  const data = new Map<string, string>();
  return { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => void data.set(k, v) };
}

const result = (
  puzzleNumber: number,
  companySolved = true,
  guessesUsed = 3,
  meaningCorrect = true,
): GameResult => ({
  puzzleNumber,
  companySolved,
  guessesUsed,
  meaningCorrect,
});

describe('shareText', () => {
  it('labels a practice game', () => {
    expect(shareText(result(3), undefined, true).split('\n')[0]).toBe('Decorped #3 (practice)');
  });

  it('matches the agreed format', () => {
    expect(shareText(result(12))).toBe('Decorped #12\nMeaning: ✅\nCompany: 🟥🟥🟩 3/6');
  });

  it('shows a failed game without spoilers', () => {
    expect(shareText(result(4, false, 6, false))).toBe(
      'Decorped #4\nMeaning: ❌\nCompany: 🟥🟥🟥🟥🟥🟥 X/6',
    );
  });

  it('adds the URL on its own line when given', () => {
    expect(shareText(result(1, true, 1), 'https://x.test/')).toBe(
      'Decorped #1\nMeaning: ✅\nCompany: 🟩 1/6\nhttps://x.test/',
    );
  });
});

describe('stats', () => {
  it('records each puzzle once', () => {
    const store = memoryStore();
    recordResult(store, result(1, true, 2));
    recordResult(store, result(1, false, 6));
    expect(loadResults(store)[1]?.guessesUsed).toBe(2);
  });

  it('keeps practice games out of daily results and stats', () => {
    const store = memoryStore();
    const game = {
      puzzleNumber: 2,
      phase: 'done' as const,
      meaningGuess: 0,
      companyGuesses: ['a'],
    };
    saveGame(store, game, 'practice');
    recordPracticeResult(store, result(2, true, 1));
    expect(loadGame(store, 2)).toBeNull();
    expect(loadGame(store, 2, 'practice')).toEqual(game);
    expect(loadResults(store)).toEqual({});
    expect(loadPracticeResults(store)[2]?.guessesUsed).toBe(1);
    expect(computeStats(loadResults(store), 5).played).toBe(0);
  });

  it('forgets one puzzle so it can be played again', () => {
    const store = memoryStore();
    recordResult(store, result(1, true, 2));
    recordResult(store, result(2, true, 4));
    saveGame(store, { puzzleNumber: 1, phase: 'done', meaningGuess: 0, companyGuesses: ['a'] });
    forgetGame(store, 1);
    expect(loadGame(store, 1)).toBeNull();
    expect(Object.keys(loadResults(store))).toEqual(['2']);
    recordResult(store, result(1, false, 6));
    expect(loadResults(store)[1]?.guessesUsed).toBe(6);
  });

  it('saves and loads a game in progress', () => {
    const store = memoryStore();
    const game = {
      puzzleNumber: 3,
      phase: 'company' as const,
      meaningGuess: 1,
      companyGuesses: ['a'],
    };
    saveGame(store, game);
    expect(loadGame(store, 3)).toEqual(game);
    expect(loadGame(store, 4)).toBeNull();
  });

  it('survives a missing or broken store', () => {
    expect(loadResults(null)).toEqual({});
    const broken: KeyValueStore = {
      getItem: () => '{not json',
      setItem: () => {
        throw new Error('full');
      },
    };
    expect(loadResults(broken)).toEqual({});
    expect(() => recordResult(broken, result(1))).not.toThrow();
  });

  it('computes streaks and distribution', () => {
    const results = {
      1: result(1),
      2: result(2, true, 1),
      3: result(3, false, 6),
      4: result(4),
      5: result(5, true, 6),
    };
    const stats = computeStats(results, 5);
    expect(stats).toEqual({
      played: 5,
      wins: 4,
      meaningCorrect: 5,
      currentStreak: 2,
      maxStreak: 2,
      guessDistribution: [1, 0, 2, 0, 0, 1],
    });
  });

  it("keeps the streak alive until today's puzzle is played", () => {
    const results = { 1: result(1), 2: result(2) };
    expect(computeStats(results, 3).currentStreak).toBe(2);
    expect(computeStats(results, 4).currentStreak).toBe(0);
  });
});

describe('clearSaved', () => {
  it('removes only the game’s own keys', async () => {
    const { clearSaved, writeJson } = await import('../src/share/storage');
    const data = new Map<string, string>([['other:key', 'x']]);
    const store = {
      get length() {
        return data.size;
      },
      key: (i: number) => [...data.keys()][i] ?? null,
      getItem: (k: string) => data.get(k) ?? null,
      setItem: (k: string, v: string) => void data.set(k, v),
      removeItem: (k: string) => void data.delete(k),
    };
    writeJson(store, 'results', { 1: true });
    writeJson(store, 'seenHelp', true);
    clearSaved(store);
    expect([...data.keys()]).toEqual(['other:key']);
  });
});
