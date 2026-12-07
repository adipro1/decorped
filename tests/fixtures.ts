// Fictional test data. Never put real company quotes in tests.
import type { Company, Puzzle } from '../src/shared/types';

export const alpha: Company = {
  id: 'alpha-co',
  name: 'Alpha Co',
  aliases: ['Alphabetix'],
  industry: 'tech',
  country: 'US',
  founded: 2000,
  employeesBand: 4,
};
export const beta: Company = {
  id: 'beta-games',
  name: 'Béta Games',
  aliases: [],
  industry: 'gaming',
  country: 'JP',
  founded: 1990,
  employeesBand: 2,
};
export const gamma: Company = {
  id: 'gamma',
  name: 'Gamma',
  aliases: ['Alpha Foods'],
  industry: 'food-drink',
  country: 'US',
  founded: 2000,
  employeesBand: 6,
};
export const companies = [alpha, beta, gamma];

export function makePuzzle(overrides: Partial<Puzzle> = {}): Puzzle {
  return {
    number: 1,
    quote: 'We are optimising our team structure for the future.',
    revealSteps: ['Step one about [COMPANY].', 'Step two about [PRODUCT].', 'Step three.'],
    meaningOptions: ['Layoffs', 'Price increase', 'Product cancelled', 'Data breach'],
    correctMeaning: 0,
    meaningExplained: 'They fired people.',
    companyId: 'alpha-co',
    date: '2026-01-01',
    sourceUrl: 'https://example.com/news',
    sourceTitle: 'Example news',
    verified: true,
    ...overrides,
  };
}
