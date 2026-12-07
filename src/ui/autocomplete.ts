// Company autocomplete input: type to filter names and aliases, click a suggestion or press Enter for the top one.
// TODO (11 Dec issue): arrow-key navigation, Escape to close, ARIA combobox roles.
import type { Company } from '../shared/types';
import { searchCompanies } from '../game';
import { h } from './dom';

export function autocomplete(
  excludeIds: readonly string[],
  onPick: (company: Company) => void,
): HTMLElement {
  const input = h('input', {
    type: 'text',
    placeholder: 'Type a company…',
    autocomplete: 'off',
    'aria-label': 'Guess the company',
  });
  const list = h('ul', { class: 'suggestions' });

  const matches = (): Company[] =>
    searchCompanies(input.value)
      .filter((c) => !excludeIds.includes(c.id))
      .slice(0, 8);

  const renderList = (): void => {
    list.replaceChildren(
      ...matches().map((company) => {
        const item = h('li', {}, h('button', { type: 'button' }, company.name));
        item.addEventListener('click', () => onPick(company));
        return item;
      }),
    );
  };

  input.addEventListener('input', renderList);
  input.addEventListener('keydown', (event) => {
    const first = matches()[0];
    if (event.key === 'Enter' && first) onPick(first);
  });
  queueMicrotask(() => input.focus());
  return h('div', { class: 'autocomplete' }, input, list);
}
