import { describe, expect, it } from 'vitest';
import {
  answerMeaning,
  guessCompany,
  meaningAnswerUnseen,
  missCount,
  newGame,
  restoreGame,
} from '../src/game/state';
import { extraHints, visibleRevealSteps } from '../src/game/reveal';
import { resultFor } from '../src/game/score';
import { companies, makePuzzle } from './fixtures';

const puzzle = makePuzzle({ companyId: 'alpha-co', correctMeaning: 2 });

describe('game state machine', () => {
  it('starts in round 1', () => {
    expect(newGame(5)).toEqual({
      puzzleNumber: 5,
      phase: 'meaning',
      meaningGuess: null,
      companyGuesses: [],
    });
  });

  it('moves to round 2 after one meaning answer, right or wrong', () => {
    const s = answerMeaning(newGame(1), puzzle, 0);
    expect(s.phase).toBe('company');
    expect(s.meaningGuess).toBe(0);
    expect(answerMeaning(s, puzzle, 2)).toBe(s); // only one try
  });

  it('rejects meaning options that do not exist', () => {
    expect(() => answerMeaning(newGame(1), puzzle, 4)).toThrow(RangeError);
  });

  it('ignores company guesses during round 1', () => {
    const s = newGame(1);
    expect(guessCompany(s, puzzle, 'alpha-co')).toBe(s);
  });

  it('ends on a correct company guess', () => {
    let s = answerMeaning(newGame(1), puzzle, 2);
    s = guessCompany(s, puzzle, 'x');
    s = guessCompany(s, puzzle, 'alpha-co');
    expect(s.phase).toBe('done');
    expect(resultFor(s, puzzle)).toEqual({
      puzzleNumber: 1,
      meaningCorrect: true,
      companySolved: true,
      guessesUsed: 2,
    });
  });

  it('ends after 6 wrong guesses and ignores repeats', () => {
    let s = answerMeaning(newGame(1), puzzle, 0);
    s = guessCompany(s, puzzle, 'a');
    s = guessCompany(s, puzzle, 'a');
    expect(s.companyGuesses).toEqual(['a']);
    for (const id of ['b', 'c', 'd', 'e']) s = guessCompany(s, puzzle, id);
    expect(s.phase).toBe('company');
    s = guessCompany(s, puzzle, 'f');
    expect(s.phase).toBe('done');
    expect(resultFor(s, puzzle)).toEqual({
      puzzleNumber: 1,
      meaningCorrect: false,
      companySolved: false,
      guessesUsed: 6,
    });
    expect(guessCompany(s, puzzle, 'alpha-co')).toBe(s);
  });
});

describe('reveal steps', () => {
  it('shows nothing in round 1, the first step when round 2 starts, and one more per miss', () => {
    let s = newGame(1);
    expect(visibleRevealSteps(s, puzzle)).toEqual([]);
    s = answerMeaning(s, puzzle, 0);
    expect(visibleRevealSteps(s, puzzle)).toEqual(puzzle.revealSteps.slice(0, 1));
    s = guessCompany(s, puzzle, 'x');
    expect(visibleRevealSteps(s, puzzle)).toEqual(puzzle.revealSteps.slice(0, 2));
    s = guessCompany(s, puzzle, 'y');
    expect(missCount(s, puzzle)).toBe(2);
    expect(visibleRevealSteps(s, puzzle)).toEqual(puzzle.revealSteps.slice(0, 3));
  });

  it('never shows more steps than exist, and shows all at the end', () => {
    let s = answerMeaning(newGame(1), puzzle, 0);
    for (const id of ['a', 'b', 'c', 'd']) s = guessCompany(s, puzzle, id);
    expect(visibleRevealSteps(s, puzzle)).toHaveLength(3);
    s = guessCompany(s, puzzle, 'alpha-co');
    expect(visibleRevealSteps(s, puzzle)).toEqual(puzzle.revealSteps);
  });
});

describe('extraHints', () => {
  it('gives the founding year, industry, then country, once all three article clues are shown', () => {
    let s = answerMeaning(newGame(1), puzzle, 0);
    expect(extraHints(newGame(1), puzzle)).toEqual([]);
    s = guessCompany(s, puzzle, 'a');
    s = guessCompany(s, puzzle, 'b');
    expect(extraHints(s, puzzle)).toEqual([]); // clue 3 of 3 is showing
    s = guessCompany(s, puzzle, 'c');
    expect(extraHints(s, puzzle)).toEqual(['founded']);
    s = guessCompany(s, puzzle, 'd');
    expect(extraHints(s, puzzle)).toEqual(['founded', 'industry']);
    s = guessCompany(s, puzzle, 'e');
    expect(extraHints(s, puzzle)).toEqual(['founded', 'industry', 'country']);
    expect(extraHints(guessCompany(s, puzzle, 'alpha-co'), puzzle)).toEqual([]);
  });

  it('skips facts the board already shows', () => {
    let s = answerMeaning(newGame(1), puzzle, 0);
    for (const id of ['a', 'b', 'c', 'd']) s = guessCompany(s, puzzle, id);
    expect(extraHints(s, puzzle, new Set(['industry']))).toEqual(['founded', 'country']);
    expect(extraHints(s, puzzle, new Set(['founded', 'industry', 'country']))).toEqual([]);
  });
});

describe('meaningAnswerUnseen', () => {
  it('is true only between answering round 1 and the first company guess, for that puzzle', () => {
    const answered = answerMeaning(newGame(1), puzzle, 0);
    expect(meaningAnswerUnseen(answered, 1)).toBe(true);
    expect(meaningAnswerUnseen(answered, 2)).toBe(false);
    expect(meaningAnswerUnseen(answered, null)).toBe(false);
    expect(meaningAnswerUnseen(newGame(1), 1)).toBe(false);
    expect(meaningAnswerUnseen(guessCompany(answered, puzzle, 'x'), 1)).toBe(false);
  });
});

describe('restoring a saved game', () => {
  const ids = companies.map((c) => c.id);
  const saved = {
    puzzleNumber: 3,
    phase: 'company',
    meaningGuess: 2,
    companyGuesses: ['beta-games'],
  };

  it('keeps a save that fits the content', () => {
    expect(restoreGame(saved, 3, puzzle, ids)).toEqual(saved);
  });

  it('starts over when a guessed company no longer exists', () => {
    const old = { ...saved, companyGuesses: ['removed-co'] };
    expect(restoreGame(old, 3, puzzle, ids)).toEqual(newGame(3));
  });

  it('starts over on a damaged or mismatched save', () => {
    expect(restoreGame(null, 3, puzzle, ids)).toEqual(newGame(3));
    expect(restoreGame('junk', 3, puzzle, ids)).toEqual(newGame(3));
    expect(restoreGame({ ...saved, puzzleNumber: 4 }, 3, puzzle, ids)).toEqual(newGame(3));
    expect(restoreGame({ ...saved, phase: 'won' }, 3, puzzle, ids)).toEqual(newGame(3));
    expect(restoreGame({ ...saved, meaningGuess: 9 }, 3, puzzle, ids)).toEqual(newGame(3));
    expect(restoreGame({ ...saved, companyGuesses: undefined }, 3, puzzle, ids)).toEqual(
      newGame(3),
    );
  });
});
