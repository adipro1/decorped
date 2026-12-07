// End screen: full quote, company, date, source link, what it actually meant, and the share button.
import type { Company, GameResult, Puzzle } from '../shared/types';
import { shareText } from '../share/shareText';
import { button, h } from './dom';

export function endScreen(
  puzzle: Puzzle,
  answer: Company,
  result: GameResult,
  onStats: () => void,
): HTMLElement {
  const text = shareText(result, location.origin + import.meta.env.BASE_URL);
  const status = h('span', { class: 'status', role: 'status' });
  const share = button('Share', () => {
    void copyToClipboard(text).then((ok) => {
      status.textContent = ok ? 'Copied!' : 'Copy the text below.';
    });
  });

  return h(
    'section',
    { class: 'end' },
    h('h2', {}, result.companySolved ? 'You got it!' : 'Out of guesses'),
    h('blockquote', {}, `“${puzzle.quote}”`),
    h('p', {}, h('strong', {}, answer.name), ` · ${puzzle.date}`),
    h('p', {}, h('strong', {}, 'What it actually meant: '), puzzle.meaningExplained),
    h(
      'p',
      {},
      h(
        'a',
        { href: puzzle.sourceUrl, target: '_blank', rel: 'noopener noreferrer' },
        puzzle.sourceTitle,
      ),
    ),
    h('pre', { class: 'share-text' }, text),
    h('div', { class: 'row' }, share, button('Stats', onStats), status),
  );
}

async function copyToClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}
