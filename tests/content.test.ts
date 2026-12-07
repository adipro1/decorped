import { describe, expect, it } from 'vitest';
import { validateCompanies, validatePuzzles } from '../scripts/content-rules';
import { COMPANIES, PUZZLES } from '../src/game/content';

describe('content files', () => {
  it('pass the development content rules', () => {
    expect(validateCompanies(COMPANIES)).toEqual([]);
    expect(validatePuzzles(PUZZLES, COMPANIES, { production: false })).toEqual([]);
  });
});
