// Builds the spoiler-free share text, e.g. "Decorped #12 / Meaning: ✅ / Company: 🟥🟥🟩 3/6".
import { MAX_COMPANY_GUESSES } from '../shared/types';
import type { GameResult } from '../shared/types';

export const GAME_NAME = 'Decorped';

export function shareText(result: GameResult, url?: string): string {
  const misses = result.companySolved ? result.guessesUsed - 1 : result.guessesUsed;
  const squares = '🟥'.repeat(misses) + (result.companySolved ? '🟩' : '');
  const score = result.companySolved
    ? `${result.guessesUsed}/${MAX_COMPANY_GUESSES}`
    : `X/${MAX_COMPANY_GUESSES}`;
  const lines = [
    `${GAME_NAME} #${result.puzzleNumber}`,
    `Meaning: ${result.meaningCorrect ? '✅' : '❌'}`,
    `Company: ${squares} ${score}`,
  ];
  if (url) lines.push(url);
  return lines.join('\n');
}
