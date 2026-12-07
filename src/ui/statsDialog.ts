// Stats dialog: games played, win rate, streaks and the guess distribution.
import type { Stats } from '../share/stats';
import { button, h } from './dom';

export function openStatsDialog(stats: Stats): void {
  const winRate = stats.played === 0 ? 0 : Math.round((stats.wins / stats.played) * 100);
  const dialog = h(
    'dialog',
    { class: 'stats' },
    h('h2', {}, 'Statistics'),
    h(
      'ul',
      {},
      h('li', {}, `Played: ${stats.played}`),
      h('li', {}, `Company found: ${winRate}%`),
      h('li', {}, `Meaning correct: ${stats.meaningCorrect}`),
      h('li', {}, `Current streak: ${stats.currentStreak}`),
      h('li', {}, `Best streak: ${stats.maxStreak}`),
    ),
    h('h3', {}, 'Guesses'),
    h('ol', {}, ...stats.guessDistribution.map((n) => h('li', {}, String(n)))),
  );
  dialog.append(button('Close', () => dialog.close()));
  dialog.addEventListener('close', () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}
