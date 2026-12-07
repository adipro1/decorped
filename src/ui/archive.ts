// Archive and practice mode: play past puzzles without affecting stats. Placeholder until the 12 Dec issue.
import { h } from './dom';

export function archiveScreen(): HTMLElement {
  return h('section', { class: 'archive' }, h('p', {}, 'Archive and practice mode: coming soon.'));
}
