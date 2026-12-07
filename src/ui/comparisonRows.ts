// Comparison rows: one row per company guess showing industry, country, founded and size hints.
import { EMPLOYEES_BANDS } from '../shared/types';
import type { Company } from '../shared/types';
import { compareCompanies } from '../game';
import { h } from './dom';

const ARROW = {
  earlier: '⬇ earlier',
  later: '⬆ later',
  bigger: '⬆ bigger',
  smaller: '⬇ smaller',
  match: '✔',
};

export function comparisonRows(guesses: readonly Company[], answer: Company): HTMLElement {
  const header = h(
    'tr',
    {},
    h('th', {}, 'Guess'),
    h('th', {}, 'Industry'),
    h('th', {}, 'Country'),
    h('th', {}, 'Founded'),
    h('th', {}, 'Size'),
  );
  const rows = guesses.map((guess) => {
    const c = compareCompanies(guess, answer);
    const cell = (ok: boolean, text: string): HTMLTableCellElement =>
      h('td', { class: ok ? 'hit' : 'miss' }, text);
    return h(
      'tr',
      { class: c.correct ? 'correct' : '' },
      h('td', {}, guess.name),
      cell(c.industry === 'match', guess.industry),
      cell(c.country === 'match', guess.country),
      cell(c.founded === 'match', `${guess.founded} ${ARROW[c.founded]}`),
      cell(c.size === 'match', `${EMPLOYEES_BANDS[guess.employeesBand]} ${ARROW[c.size]}`),
    );
  });
  return h('table', { class: 'comparison' }, h('thead', {}, header), h('tbody', {}, ...rows));
}
