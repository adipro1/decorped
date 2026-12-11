import { describe, expect, it } from 'vitest';
import {
  countOf,
  countryName,
  formatCountdown,
  hasLongWord,
  withSoftBreaks,
  hintKinds,
  isGenericExplanation,
  msUntilNextPuzzle,
  splitClue,
  splitMasked,
  startsMidSentence,
} from '../src/ui/format';

describe('splitMasked', () => {
  it('splits hidden names out of a reveal step', () => {
    expect(splitMasked('Today [COMPANY] said [PRODUCT] ends.')).toEqual([
      { text: 'Today ', hidden: false },
      { text: 'company', hidden: true },
      { text: ' said ', hidden: false },
      { text: 'product', hidden: true },
      { text: ' ends.', hidden: false },
    ]);
  });

  it('keeps text without hidden names as one part', () => {
    expect(splitMasked('Nothing hidden.')).toEqual([{ text: 'Nothing hidden.', hidden: false }]);
  });

  it('handles a hidden name at the very start and end', () => {
    expect(splitMasked('[COMPANY]')).toEqual([{ text: 'company', hidden: true }]);
  });
});

describe('countdown', () => {
  it('counts to the next local midnight', () => {
    expect(msUntilNextPuzzle(new Date(2026, 11, 10, 23, 0, 0))).toBe(3_600_000);
  });

  it('formats hours, minutes and seconds', () => {
    expect(formatCountdown(3_723_000)).toBe('01:02:03');
    expect(formatCountdown(-5)).toBe('00:00:00');
  });
});

describe('countryName', () => {
  it('uses short names for long countries', () => {
    expect(countryName('US')).toBe('USA');
    expect(countryName('JP')).toBe('Japan');
  });
});

describe('hintKinds', () => {
  it('colours each hint the way the board does', () => {
    expect(
      hintKinds({
        industry: 'miss',
        country: 'match',
        founded: 'later',
        size: 'match',
        correct: false,
      }),
    ).toEqual(['miss', 'match', 'dir', 'match']);
    expect(
      hintKinds({
        industry: 'match',
        country: 'match',
        founded: 'match',
        size: 'match',
        correct: true,
      }),
    ).toEqual(['match', 'match', 'match', 'match']);
  });
});

describe('countOf', () => {
  it('uses the singular only for exactly one', () => {
    expect(countOf(1, 'game')).toBe('1 game');
    expect(countOf(0, 'game')).toBe('0 games');
    expect(countOf(3, 'game')).toBe('3 games');
  });
  it('takes an irregular plural', () => {
    expect(countOf(1, 'guess', 'guesses')).toBe('1 guess');
    expect(countOf(4, 'guess', 'guesses')).toBe('4 guesses');
  });
});

describe('hasLongWord', () => {
  it('flags single words too long for a phone tile', () => {
    expect(hasLongWord('Entertainment')).toBe(true);
    expect(hasLongWord('Luxembourg')).toBe(true);
    expect(hasLongWord('South Korea')).toBe(false);
    expect(hasLongWord('100k–500k')).toBe(false);
    expect(hasLongWord('USA')).toBe(false);
  });
});

describe('withSoftBreaks', () => {
  it('adds a soft hyphen to known long words only', () => {
    expect(withSoftBreaks('Entertainment')).toBe('Enter­tainment');
    expect(withSoftBreaks('Denmark')).toBe('Denmark');
    expect(withSoftBreaks('South Korea')).toBe('South Korea');
  });
});

describe('splitClue', () => {
  it('marks the quote inside a reveal step as already seen', () => {
    const parts = splitClue(
      'Before. Said the quote here. [COMPANY] after.',
      'Said the quote here.',
    );
    expect(parts).toEqual([
      { text: 'Before. ', hidden: false, seen: false },
      { text: 'Said the quote here.', hidden: false, seen: true },
      { text: ' ', hidden: false, seen: false },
      { text: 'company', hidden: true, seen: false },
      { text: ' after.', hidden: false, seen: false },
    ]);
  });

  it('leaves a step without the quote as it is', () => {
    expect(splitClue('No match.', 'Elsewhere.')).toEqual([
      { text: 'No match.', hidden: false, seen: false },
    ]);
  });
});

describe('startsMidSentence', () => {
  it('is true for a quote that starts with a lowercase letter', () => {
    expect(startsMidSentence('cutting back on things.')).toBe(true);
    expect(startsMidSentence('We are cutting back.')).toBe(false);
    expect(startsMidSentence('2026 will be different.')).toBe(false);
  });
});

describe('isGenericExplanation', () => {
  it('hides explanations that only restate the meaning', () => {
    expect(isGenericExplanation('The company cut jobs.')).toBe(true);
    expect(isGenericExplanation('The company is shutting down a service.')).toBe(true);
  });

  it('keeps explanations with a number or a name', () => {
    expect(isGenericExplanation('The company cut about 400 jobs.')).toBe(false);
    expect(isGenericExplanation('The company is closing its Springfield factory.')).toBe(false);
  });
});
