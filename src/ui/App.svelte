<script lang="ts">
  // Today's game: header, round 1, round 2 and the end screen. Saves progress after every move.
  import type { Company, GameState } from '../shared/types';
  import {
    IS_DEMO_CONTENT,
    PUZZLES,
    answerMeaning,
    companyById,
    guessCompany,
    newGame,
    puzzleFor,
    puzzleNumberFor,
    resultFor,
  } from '../game';
  import {
    computeStats,
    forgetGame,
    loadGame,
    loadResults,
    recordResult,
    saveGame,
  } from '../share/stats';
  import { browserStore, readJson, writeJson } from '../share/storage';
  import CompanyRound from './CompanyRound.svelte';
  import EndScreen from './EndScreen.svelte';
  import HelpDialog from './HelpDialog.svelte';
  import Icon from './Icon.svelte';
  import MeaningRound from './MeaningRound.svelte';
  import Quote from './Quote.svelte';
  import StatsDialog from './StatsDialog.svelte';
  import Steps from './Steps.svelte';
  import Toast from './Toast.svelte';
  import { prefersReducedMotion, rise } from './motion';

  const store = browserStore();
  // Before launch day there is no puzzle yet, so show #1 as a preview.
  const today = Math.max(1, puzzleNumberFor(new Date()));
  // Demo builds let developers switch puzzles and replay; real builds always play today's.
  let number = $state(today);
  const puzzle = $derived(puzzleFor(number));
  const answer = $derived(companyById(puzzle.companyId));

  // $state.raw: the engine returns a new state object on every move, so no deep reactivity is needed.
  let game: GameState = $state.raw(loadGame(store, today) ?? newGame(today));
  // Keeps the previous screen up for a moment so the player sees the result of their last move.
  let held: GameState['phase'] | null = $state(null);
  let dialog: 'help' | 'stats' | null = $state(null);
  // First visit: let the page appear before the help sheet slides over it.
  $effect(() => {
    if (readJson<boolean>(store, 'seenHelp')) return;
    const timer = setTimeout(() => (dialog ??= 'help'), prefersReducedMotion() ? 100 : 450);
    return () => clearTimeout(timer);
  });
  let toast = $state('');

  const view = $derived(held ?? game.phase);
  const meaningCorrect = $derived(
    game.meaningGuess === null ? null : game.meaningGuess === puzzle.correctMeaning,
  );
  const result = $derived(resultFor(game, puzzle));

  function update(next: GameState): void {
    game = next;
    saveGame(store, next);
    if (next.phase === 'done') recordResult(store, resultFor(next, puzzle));
  }

  function hold(phase: GameState['phase'], ms: number): void {
    held = phase;
    setTimeout(() => (held = null), prefersReducedMotion() ? Math.min(ms, 600) : ms);
  }

  function onanswer(index: number): void {
    hold('meaning', 1100);
    update(answerMeaning(game, puzzle, index));
  }

  function onguess(company: Company): void {
    const next = guessCompany(game, puzzle, company.id);
    // Let the last row of tiles flip before the end screen appears.
    if (next.phase === 'done') hold('company', 1500);
    update(next);
  }

  function play(n: number, fresh = false): void {
    if (fresh) forgetGame(store, n);
    held = null;
    number = n;
    game = loadGame(store, n) ?? newGame(n);
  }

  function showToast(message: string): void {
    toast = message;
    setTimeout(() => (toast = ''), 1800);
  }

  function closeDialog(): void {
    if (dialog === 'help') writeJson(store, 'seenHelp', true);
    dialog = null;
  }
</script>

{#if IS_DEMO_CONTENT}
  <div class="demo" role="note">
    <span>Demo puzzles: placeholder text, not real quotes.</span>
    <span class="dev">
      Puzzle
      {#each PUZZLES.map((_v, i) => i + 1) as n (n)}
        <button type="button" aria-pressed={number === n} onclick={() => play(n)}>
          {n}
        </button>
      {/each}
      <button type="button" onclick={() => play(number, true)}>Play again</button>
    </span>
  </div>
{/if}

<header class="bar">
  <button type="button" class="icon" aria-label="How to play" onclick={() => (dialog = 'help')}>
    <Icon name="help" />
  </button>
  <span class="logo">Decorped</span>
  <button type="button" class="icon" aria-label="Statistics" onclick={() => (dialog = 'stats')}>
    <Icon name="stats" />
  </button>
</header>

<main class="col">
  {#key view}
    <div in:rise>
      {#if view === 'done'}
        <EndScreen
          {puzzle}
          {answer}
          guesses={game.companyGuesses.map((id) => companyById(id))}
          {result}
          onstats={() => (dialog = 'stats')}
          ontoast={showToast}
        />
      {:else}
        <Steps round={view} {meaningCorrect} />
        {#if view === 'meaning'}
          <Quote text={puzzle.quote} />
          <MeaningRound
            options={puzzle.meaningOptions}
            correct={puzzle.correctMeaning}
            chosen={game.meaningGuess}
            {onanswer}
          />
        {:else}
          <CompanyRound {puzzle} {game} {answer} locked={held !== null} {onguess} />
        {/if}
      {/if}
    </div>
  {/key}
</main>

{#if dialog === 'help'}
  <HelpDialog onclose={closeDialog} />
{:else if dialog === 'stats'}
  <StatsDialog
    stats={computeStats(loadResults(store), number)}
    today={game.phase === 'done' && result.companySolved ? result.guessesUsed : null}
    onclose={closeDialog}
  />
{/if}

{#if toast}
  <Toast message={toast} />
{/if}

<style>
  .demo {
    position: relative;
    z-index: 1;
    margin: 0;
    padding: 6px 16px;
    background: var(--soft);
    color: var(--muted);
    font-size: 0.8125rem;
    text-align: center;
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    align-items: center;
    gap: 4px 16px;
  }
  .dev {
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .dev button {
    min-width: 28px;
    height: 26px;
    padding: 0 8px;
    border: 1px solid var(--line-strong);
    border-radius: 6px;
    background: var(--bg);
    color: var(--ink);
    font-size: 0.8125rem;
    font-weight: 600;
  }
  .dev button[aria-pressed='true'] {
    background: var(--ink);
    border-color: var(--ink);
    color: var(--bg);
  }
  .bar {
    position: relative;
    z-index: 1;
    background: var(--bg);
    height: 64px;
    padding: 0 16px;
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    border-bottom: 1px solid var(--line);
  }
  .bar .icon:last-child {
    justify-self: end;
  }
  .logo {
    font-family: var(--serif);
    font-size: 1.75rem;
    font-weight: 500;
    letter-spacing: -0.01em;
  }
  .icon {
    width: 44px;
    height: 44px;
    border: 0;
    border-radius: 10px;
    background: transparent;
    display: grid;
    place-items: center;
    transition: background-color 0.2s ease;
  }
  .icon:hover {
    background: var(--soft);
  }
  .col {
    width: 100%;
    max-width: 640px;
    margin: 0 auto;
    padding: var(--space-6) 20px var(--space-7);
  }
  @media (max-width: 560px) {
    .bar {
      height: 56px;
      padding: 0 8px;
    }
    .logo {
      font-size: 1.5rem;
    }
    .col {
      padding-top: var(--space-5);
    }
  }
</style>
