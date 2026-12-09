import { describe, expect, it } from 'vitest';
import {
  countOf,
  launchDayLabel,
  msUntilLaunch,
  countryName,
  formatCountdown,
  hintKinds,
  msUntilNextPuzzle,
  splitMasked,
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

describe('launch countdown', () => {
  it('counts to local midnight on launch day', () => {
    expect(msUntilLaunch(new Date(2026, 11, 9, 23, 0, 0))).toBe(60 * 60 * 1000);
    expect(msUntilLaunch(new Date(2026, 11, 8, 0, 0, 0))).toBe(2 * 24 * 60 * 60 * 1000);
  });
  it('is zero or less once launch day has started', () => {
    expect(msUntilLaunch(new Date(2026, 11, 10, 0, 0, 0))).toBe(0);
    expect(msUntilLaunch(new Date(2026, 11, 10, 9, 0, 0))).toBeLessThan(0);
  });
  it('names launch day in words', () => {
    expect(launchDayLabel()).toBe('Thursday 10 December');
  });
});
