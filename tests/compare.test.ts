import { describe, expect, it } from 'vitest';
import { compareCompanies } from '../src/game/compare';
import { alpha, beta, gamma } from './fixtures';

describe('compareCompanies', () => {
  it('reports a correct guess', () => {
    expect(compareCompanies(alpha, alpha)).toEqual({
      industry: 'match',
      country: 'match',
      founded: 'match',
      size: 'match',
      correct: true,
    });
  });

  it('describes the answer relative to the guess', () => {
    // Answer beta (JP, 1990, band 2) vs guess alpha (US, 2000, band 4).
    expect(compareCompanies(alpha, beta)).toEqual({
      industry: 'miss',
      country: 'miss',
      founded: 'earlier',
      size: 'smaller',
      correct: false,
    });
    expect(compareCompanies(beta, alpha)).toMatchObject({ founded: 'later', size: 'bigger' });
  });

  it('matches individual facts on a wrong guess', () => {
    expect(compareCompanies(gamma, alpha)).toEqual({
      industry: 'miss',
      country: 'match',
      founded: 'match',
      size: 'smaller',
      correct: false,
    });
  });
});
