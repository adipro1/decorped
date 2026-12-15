import { describe, expect, it } from 'vitest';
import { validateCompanies, validatePuzzles } from '../scripts/content-rules';
import { ALL_PUZZLES, COMPANIES } from '../src/game/content';

describe('content files', () => {
  it('pass the development content rules', () => {
    expect(validateCompanies(COMPANIES)).toEqual([]);
    expect(validatePuzzles(ALL_PUZZLES, COMPANIES, { production: false })).toEqual([]);
  });
});
