import { describe, expect, it } from 'vitest';
import { mentions, validateCompanies, validatePuzzles } from '../scripts/content-rules';
import { alpha, companies, makePuzzle } from './fixtures';

const prod = { production: true };
const dev = { production: false };

describe('validatePuzzles', () => {
  it('accepts a good puzzle', () => {
    expect(validatePuzzles([makePuzzle()], companies, prod)).toEqual([]);
  });

  it('rejects a verified placeholder only in production', () => {
    const p = makePuzzle({ quote: 'PLACEHOLDER: paste a real quote here' });
    expect(validatePuzzles([p], companies, prod)).toEqual([
      'Nothing to release: puzzle #1 is not verified yet. A human must check it against its source first.',
      'Puzzle #1 (position 1): marked verified but the quote is still a placeholder.',
    ]);
    expect(validatePuzzles([p], companies, dev)).toEqual([]);
  });

  it('requires an https sourceUrl', () => {
    expect(
      validatePuzzles([makePuzzle({ sourceUrl: 'http://example.com' })], companies, dev)[0],
    ).toMatch(/https/);
    expect(validatePuzzles([makePuzzle({ sourceUrl: '' })], companies, dev)[0]).toMatch(/https/);
  });

  it('requires a known companyId', () => {
    expect(validatePuzzles([makePuzzle({ companyId: 'nope' })], companies, dev)[0]).toMatch(
      /not in the company list/,
    );
  });

  it('rejects quotes or reveal steps that name the company or an alias', () => {
    const inQuote = makePuzzle({ quote: 'At alpha co, we are evolving.' });
    expect(validatePuzzles([inQuote], companies, dev)[0]).toMatch(/quote gives away/);
    const inStep = makePuzzle({ revealSteps: ['Fine.', 'Alphabetix announced today…'] });
    expect(validatePuzzles([inStep], companies, dev)[0]).toMatch(/reveal step 2 gives away/);
  });

  it('requires exactly 4 meaning options and a correctMeaning in range', () => {
    expect(
      validatePuzzles([makePuzzle({ meaningOptions: ['a', 'b', 'c'] })], companies, dev),
    ).toHaveLength(1);
    expect(validatePuzzles([makePuzzle({ correctMeaning: 4 })], companies, dev)).toHaveLength(1);
    expect(validatePuzzles([makePuzzle({ correctMeaning: -1 })], companies, dev)).toHaveLength(1);
  });

  it('rejects duplicate quotes, ignoring case and punctuation', () => {
    const a = makePuzzle({ number: 1 });
    const b = makePuzzle({ number: 2, quote: a.quote.toUpperCase().replace('.', '!') });
    expect(validatePuzzles([a, b], companies, dev)[0]).toMatch(/same quote as puzzle #1/);
  });

  it('requires puzzle numbers 1, 2, 3… in list order', () => {
    expect(validatePuzzles([makePuzzle({ number: 2 })], companies, dev)[0]).toMatch(
      /number must be 1/,
    );
  });
});

describe('validateCompanies', () => {
  it('accepts good companies', () => {
    expect(validateCompanies(companies)).toEqual([]);
  });

  it('rejects bad facts and duplicate ids', () => {
    const bad = { ...alpha, id: 'Bad Id', country: 'usa', employeesBand: 9 as 1 };
    expect(validateCompanies([bad])).toHaveLength(3);
    expect(validateCompanies([alpha, alpha])[0]).toMatch(/duplicate/);
  });
});

describe('mentions', () => {
  it('matches whole words only', () => {
    expect(mentions('We love Meta products', 'Meta')).toBe(true);
    expect(mentions('Our metadata policy', 'Meta')).toBe(false);
    expect(mentions('Nestlé announced', 'nestle')).toBe(true);
  });
});
