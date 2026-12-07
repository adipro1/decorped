// Screens: renders today's game for the current phase (round 1, round 2, end) and saves progress.
import { MAX_COMPANY_GUESSES } from '../shared/types';
import type { GameState } from '../shared/types';
import {
  IS_DEMO_CONTENT,
  answerMeaning,
  companyById,
  guessCompany,
  newGame,
  puzzleFor,
  puzzleNumberFor,
  resultFor,
  visibleRevealSteps,
} from '../game';
import { GAME_NAME } from '../share/shareText';
import { computeStats, loadGame, loadResults, recordResult, saveGame } from '../share/stats';
import { browserStore } from '../share/storage';
import { autocomplete } from './autocomplete';
import { comparisonRows } from './comparisonRows';
import { button, h } from './dom';
import { endScreen } from './endScreen';
import { openStatsDialog } from './statsDialog';

export function startApp(root: HTMLElement, now: Date = new Date()): void {
  const store = browserStore();
  // Before launch day there is no puzzle yet, so show #1 as a preview.
  const today = Math.max(1, puzzleNumberFor(now));
  const puzzle = puzzleFor(today);
  const answer = companyById(puzzle.companyId);
  let state: GameState = loadGame(store, today) ?? newGame(today);

  const showStats = (): void => openStatsDialog(computeStats(loadResults(store), today));

  const update = (next: GameState): void => {
    state = next;
    saveGame(store, state);
    if (state.phase === 'done') recordResult(store, resultFor(state, puzzle));
    render();
  };

  const roundOne = (): HTMLElement =>
    h(
      'section',
      {},
      h('h2', {}, 'Round 1: What really happened?'),
      h(
        'div',
        { class: 'options' },
        ...puzzle.meaningOptions.map((option, i) =>
          button(option, () => update(answerMeaning(state, puzzle, i))),
        ),
      ),
    );

  const roundOneFeedback = (): HTMLElement => {
    const correct = state.meaningGuess === puzzle.correctMeaning;
    const right = puzzle.meaningOptions[puzzle.correctMeaning] ?? '';
    return h(
      'p',
      { class: correct ? 'hit' : 'miss' },
      correct ? `✅ ${right}` : `❌ It was: ${right}`,
    );
  };

  const roundTwo = (): HTMLElement => {
    const guesses = state.companyGuesses.map(companyById);
    const steps = visibleRevealSteps(state, puzzle);
    return h(
      'section',
      {},
      roundOneFeedback(),
      h('h2', {}, 'Round 2: Who said it?'),
      h('p', {}, `Guess ${state.companyGuesses.length + 1} of ${MAX_COMPANY_GUESSES}`),
      autocomplete(state.companyGuesses, (company) =>
        update(guessCompany(state, puzzle, company.id)),
      ),
      guesses.length > 0 && comparisonRows(guesses, answer),
      steps.length > 0 && h('ol', { class: 'reveal' }, ...steps.map((s) => h('li', {}, s))),
    );
  };

  const done = (): HTMLElement =>
    h(
      'div',
      {},
      roundOneFeedback(),
      comparisonRows(state.companyGuesses.map(companyById), answer),
      endScreen(puzzle, answer, resultFor(state, puzzle), showStats),
    );

  const render = (): void => {
    const parts: (Node | false)[] = [
      IS_DEMO_CONTENT &&
        h(
          'div',
          { class: 'demo-banner', role: 'note' },
          'Demo content: these puzzles are placeholders, not real quotes.',
        ),
      h('header', {}, h('h1', {}, `${GAME_NAME} #${today}`), button('Stats', showStats)),
      state.phase !== 'done' && h('blockquote', { class: 'quote' }, `“${puzzle.quote}”`),
      state.phase === 'meaning' ? roundOne() : state.phase === 'company' ? roundTwo() : done(),
    ];
    root.replaceChildren(...parts.filter((p): p is Node => p !== false));
  };

  render();
}
