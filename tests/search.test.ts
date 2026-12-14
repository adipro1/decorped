import { describe, expect, it } from 'vitest';
import {
  isExactMatch,
  matchedAlias,
  normalize,
  searchCompanyList,
  withinOneEdit,
} from '../src/game/search';
import { alpha, beta, companies, gamma } from './fixtures';

describe('searchCompanies', () => {
  it('is case-insensitive', () => {
    expect(searchCompanyList(companies, 'ALPHA CO')).toEqual([alpha]);
  });

  it('is accent-insensitive in both directions', () => {
    expect(searchCompanyList(companies, 'beta')).toEqual([beta]);
    expect(searchCompanyList(companies, 'bétà')).toEqual([beta]);
  });

  it('matches aliases', () => {
    expect(searchCompanyList(companies, 'alphabetix')).toEqual([alpha]);
  });

  it('ranks name prefixes before word matches', () => {
    // "Alpha Co" starts with "alpha"; Gamma only has the alias "Alpha Foods", which also starts with it.
    expect(searchCompanyList(companies, 'alpha')).toEqual([alpha, gamma]);
    expect(searchCompanyList(companies, 'foods')).toEqual([gamma]);
  });

  it('ranks a name match before an alias match of the same kind', () => {
    // Gamma's name starts with "g"; Béta Games only has the word "Games", Alpha Co nothing.
    expect(searchCompanyList(companies, 'ga')).toEqual([gamma, beta]);
    expect(searchCompanyList(companies, 'alpha f')).toEqual([gamma]);
  });

  it('names the alias that matched, only when the name does not', () => {
    expect(matchedAlias(gamma, 'alpha')).toBe('Alpha Foods');
    expect(matchedAlias(alpha, 'alpha')).toBeNull();
    expect(matchedAlias(alpha, 'zzz')).toBeNull();
    expect(matchedAlias(alpha, '')).toBeNull();
  });

  it('spots an exact name or alias', () => {
    expect(isExactMatch(alpha, 'alpha co')).toBe(true);
    expect(isExactMatch(alpha, 'ALPHABETIX')).toBe(true);
    expect(isExactMatch(alpha, 'alpha')).toBe(false);
    expect(isExactMatch(alpha, '  ')).toBe(false);
  });

  it('sorts equally good matches alphabetically, whatever the list order', () => {
    // The real company file starts with the puzzle answers: its order must not leak them.
    expect(searchCompanyList([gamma, alpha], 'a')).toEqual([alpha, gamma]);
    expect(searchCompanyList([gamma, beta], 'g')).toEqual([gamma, beta]);
    expect(searchCompanyList([...companies].reverse(), 'a')).toEqual(
      searchCompanyList(companies, 'a'),
    );
  });

  it('falls back to the first word of a longer query', () => {
    expect(searchCompanyList(companies, 'gamma deluxe')).toEqual([gamma]);
  });

  it('forgives one typo in a query of five letters or more, only when nothing else matches', () => {
    expect(searchCompanyList(companies, 'gamam')).toEqual([gamma]);
    expect(searchCompanyList(companies, 'alphx')).toEqual([alpha, gamma]);
    expect(searchCompanyList(companies, 'alpha co')).toEqual([alpha]);
    expect(searchCompanyList(companies, 'gmm')).toEqual([]);
  });

  it('measures one edit', () => {
    expect(withinOneEdit('spotify', 'spotfy')).toBe(true);
    expect(withinOneEdit('google', 'gogle')).toBe(true);
    expect(withinOneEdit('amazon', 'amaozn')).toBe(true);
    expect(withinOneEdit('amazon', 'amzn')).toBe(false);
    expect(withinOneEdit('abc', 'abd')).toBe(true);
  });

  it('returns nothing for an empty query', () => {
    expect(searchCompanyList(companies, '   ')).toEqual([]);
  });

  it('normalizes punctuation and spaces', () => {
    expect(normalize('  Ça-Va  Inc. ')).toBe('ca va inc');
  });
});
