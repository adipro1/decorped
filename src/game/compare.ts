// Compares a guessed company with the answer: industry, country, founding year and size.
import type { CompareCompanies, Comparison } from '../shared/types';

function direction<Up extends string, Down extends string>(
  answer: number,
  guess: number,
  up: Up,
  down: Down,
): Up | Down | 'match' {
  if (answer === guess) return 'match';
  return answer > guess ? up : down;
}

export const compareCompanies: CompareCompanies = (guess, answer): Comparison => ({
  industry: guess.industry === answer.industry ? 'match' : 'miss',
  country: guess.country === answer.country ? 'match' : 'miss',
  // answer.founded < guess.founded means the answer is older, i.e. founded "earlier".
  founded: direction(answer.founded, guess.founded, 'later', 'earlier'),
  size: direction(answer.employeesBand, guess.employeesBand, 'bigger', 'smaller'),
  correct: guess.id === answer.id,
});
