import { describe, expect, it } from 'vitest';
import { normalize, searchCompanyList } from '../src/game/search';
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

  it('returns nothing for an empty query', () => {
    expect(searchCompanyList(companies, '   ')).toEqual([]);
  });

  it('normalizes punctuation and spaces', () => {
    expect(normalize('  Ça-Va  Inc. ')).toBe('ca va inc');
  });
});
