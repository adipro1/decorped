<script lang="ts">
  // The game: header, round 1, round 2 and the end screen, for today or (practice) a past puzzle. Saves after every move.
  import type { Company, GameState } from '../shared/types';
  import {
    IS_DEMO_CONTENT,
    PUZZLES,
    answerMeaning,
    companyById,
    guessCompany,
    newGame,
    practiceFromQuery,
    puzzleFor,
    puzzleNumberFor,
    resultFor,
  } from '../game';
  import {
    computeStats,
    forgetDailyGame,
    forgetGame,
    loadGame,
    loadPracticeResults,
    loadResults,
    recordPracticeResult,
    recordResult,
    saveGame,
  } from '../share/stats';
  import type { Mode } from '../share/stats';
  import Archive from './Archive.svelte';
  import { browserStore, readJson, writeJson } from '../share/storage';
  import { THEME_COLOR, loadTheme, saveTheme } from '../share/theme';
  import type { Theme } from '../share/theme';
  import CompanyRound from './CompanyRound.svelte';
  import EndScreen from './EndScreen.svelte';
  import HelpDialog from './HelpDialog.svelte';
  import Icon from './Icon.svelte';
  import MeaningRound from './MeaningRound.svelte';
  import PreLaunch from './PreLaunch.svelte';
  import Quote from './Quote.svelte';
  import StatsDialog from './StatsDialog.svelte';
  import Steps from './Steps.svelte';
  import Toast from './Toast.svelte';
  import { prefersReducedMotion, rise } from './motion';

  const store = browserStore();
  // Before launch day there is no puzzle yet: a countdown shows instead, and nothing counts as daily.
  const launched = puzzleNumberFor(new Date()) >= 1;
  const today = Math.max(1, puzzleNumberFor(new Date()));
  const modeFor = (n: number): Mode => (launched && n === today ? 'daily' : 'practice');
  // An older build saved a pre-launch preview of #1 as the daily game; don't let it count on launch day.
  if (!launched) forgetDailyGame(store, 1);
  let waiting = $state(!launched);
  // A `?puzzle=3` link (from the archive or a shared practice result) opens that past puzzle as practice.
  const start = practiceFromQuery(location.search, today) ?? today;
  let number = $state(start);
  const mode = $derived(modeFor(number));
  const puzzle = $derived(puzzleFor(number));
  const answer = $derived(companyById(puzzle.companyId));

  // $state.raw: the engine returns a new state object on every move, so no deep reactivity is needed.
  let game: GameState = $state.raw(loadGame(store, start, modeFor(start)) ?? newGame(start));
  // Keeps the previous screen up for a moment so the player sees the result of their last move.
  let held: GameState['phase'] | null = $state(null);
  let dialog: 'help' | 'stats' | 'archive' | null = $state(null);
  // First visit: let the page appear before the help sheet slides over it.
  $effect(() => {
    if (readJson<boolean>(store, 'seenHelp')) return;
    const timer = setTimeout(() => (dialog ??= 'help'), prefersReducedMotion() ? 100 : 450);
    return () => clearTimeout(timer);
  });
  let toast = $state('');

  // Light by default; dark only when the player switches it on (index.html applies it before first paint).
  let theme: Theme = $state(loadTheme(store));
  function toggleTheme(): void {
    theme = theme === 'dark' ? 'light' : 'dark';
    saveTheme(store, theme);
  }
  $effect(() => {
    const root = document.documentElement;
    if (theme === 'dark') root.dataset.theme = 'dark';
    else delete root.dataset.theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', THEME_COLOR[theme]);
  });

  const view = $derived(held ?? game.phase);
  const meaningCorrect = $derived(
    game.meaningGuess === null ? null : game.meaningGuess === puzzle.correctMeaning,
  );
  const result = $derived(resultFor(game, puzzle));

  function update(next: GameState): void {
    game = next;
    saveGame(store, next, mode);
    if (next.phase !== 'done') return;
    if (mode === 'daily') recordResult(store, resultFor(next, puzzle));
    else recordPracticeResult(store, resultFor(next, puzzle));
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
    // Let the last row of tiles flip (and celebrate a win) before the end screen appears.
    if (next.phase === 'done') {
      const won = resultFor(next, puzzle).companySolved;
      hold('company', won ? 1900 : 1500);
      if (won) celebrate();
    }
    update(next);
  }

  /** Win: the side stripes (or, on phones, a line under the header) pulse once, in time with the row's hop. */
  let celebrating = $state(false);
  function celebrate(): void {
    if (prefersReducedMotion()) return;
    setTimeout(() => (celebrating = true), 820);
    setTimeout(() => (celebrating = false), 1800);
  }
  $effect(() => {
    document.documentElement.classList.toggle('celebrate', celebrating);
  });

  /** Switches to a puzzle: today's (daily) or a past one (practice), and keeps the address in step. */
  function play(n: number, fresh = false): void {
    if (fresh) forgetGame(store, n);
    waiting = false;
    held = null;
    number = n;
    game = loadGame(store, n, modeFor(n)) ?? newGame(n);
    history.replaceState(null, '', n === today ? location.pathname : `?puzzle=${n}`);
    scrollTo({ top: 0, behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
  }

  /** Today's puzzle, or before launch, back to the countdown. */
  function goToday(): void {
    if (launched) return play(today);
    waiting = true;
    held = null;
    history.replaceState(null, '', location.pathname);
    scrollTo({ top: 0, behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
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
        <button type="button" aria-pressed={!waiting && number === n} onclick={() => play(n)}>
          {n}
        </button>
      {/each}
      <button type="button" onclick={() => play(number, true)}>Play again</button>
    </span>
  </div>
{/if}

<header class="bar">
  <span class="left">
    <button type="button" class="icon" aria-label="How to play" onclick={() => (dialog = 'help')}>
      <Icon name="help" />
    </button>
    <button
      type="button"
      class="icon"
      aria-label="Dark mode"
      aria-pressed={theme === 'dark'}
      onclick={toggleTheme}
    >
      <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
    </button>
  </span>
  <h1 class="logo">Decorped</h1>
  <span class="right">
    {#if launched}
      <button
        type="button"
        class="icon"
        aria-label="Past puzzles"
        onclick={() => (dialog = 'archive')}
      >
        <Icon name="calendar" />
      </button>
    {/if}
    <button type="button" class="icon" aria-label="Statistics" onclick={() => (dialog = 'stats')}>
      <Icon name="stats" />
    </button>
  </span>
</header>
{#if celebrating}<i class="sweep" aria-hidden="true"></i>{/if}
{#if mode === 'practice' && !waiting}
  <p class="practice" role="note">
    <span><b>Practice</b> · Puzzle #{number}. Doesn’t count toward your stats.</span>
    <button type="button" onclick={goToday}>
      {launched ? 'Back to today' : 'Back to the countdown'}
    </button>
  </p>
{/if}

<main class="col">
  {#if waiting}
    <PreLaunch onhelp={() => (dialog = 'help')} onlaunch={() => location.reload()} />
  {:else}
    {#key `${number}:${view}`}
      <div in:rise>
        {#if view === 'done'}
          <EndScreen
            {puzzle}
            {answer}
            practice={mode === 'practice'}
            onback={goToday}
            backLabel={launched ? 'Back to today' : 'Back to the countdown'}
            onarchive={today > 1 ? () => (dialog = 'archive') : undefined}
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
  {/if}
</main>

{#if dialog === 'help'}
  <HelpDialog onclose={closeDialog} />
{:else if dialog === 'stats'}
  <StatsDialog
    stats={computeStats(loadResults(store), today)}
    today={mode === 'daily' && game.phase === 'done' && result.companySolved
      ? result.guessesUsed
      : null}
    onclose={closeDialog}
  />
{:else if dialog === 'archive'}
  <Archive
    {today}
    current={number}
    results={{ ...loadPracticeResults(store), ...loadResults(store) }}
    onpick={(n) => play(n)}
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
    padding: 6px max(16px, env(safe-area-inset-right)) 6px max(16px, env(safe-area-inset-left));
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
    padding: 0 max(16px, env(safe-area-inset-right)) 0 max(16px, env(safe-area-inset-left));
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    border-bottom: 1px solid var(--line);
  }
  /* Phones have no side stripes, so a win draws the three colours once under the header. */
  .sweep {
    display: block;
    position: relative;
    z-index: 1;
    height: 3px;
    margin-top: -3px;
    background: linear-gradient(
      90deg,
      var(--match) 0 33.3%,
      var(--dir) 33.3% 66.6%,
      var(--accent) 66.6%
    );
    transform-origin: left;
    animation: sweep 0.95s cubic-bezier(0.3, 0, 0.2, 1) both;
  }
  @keyframes sweep {
    0% {
      transform: scaleX(0);
    }
    45% {
      transform: scaleX(1);
      opacity: 1;
    }
    100% {
      transform: scaleX(1);
      opacity: 0;
    }
  }
  @media (min-width: 768px) {
    .sweep {
      display: none;
    }
  }
  .left,
  .right {
    display: flex;
    gap: 2px;
  }
  .left {
    justify-self: start;
  }
  .right {
    justify-self: end;
  }
  /* Shown while playing a past puzzle from the archive. */
  .practice {
    position: relative;
    z-index: 1;
    margin: 0;
    padding: 9px max(16px, env(safe-area-inset-right)) 9px max(16px, env(safe-area-inset-left));
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    align-items: center;
    gap: 4px 14px;
    background: var(--note-bg);
    border-bottom: 1px solid var(--note-line);
    font-size: 0.875rem;
    text-align: center;
  }
  .practice button {
    /* A bigger tap area without moving the text: padding cancelled by a negative margin. */
    padding: 12px 8px;
    margin: -12px -8px;
    border: 0;
    background: none;
    color: var(--accent);
    font-weight: 700;
    text-decoration: underline;
  }
  .logo {
    margin: 0;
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
  /* Only where a pointer really hovers: on touch screens a hover style sticks after a tap. */
  @media (hover: hover) {
    .icon:hover {
      background: var(--soft);
    }
  }
  .col {
    width: 100%;
    max-width: 640px;
    margin: 0 auto;
    padding: var(--space-6) max(20px, env(safe-area-inset-right)) var(--space-7)
      max(20px, env(safe-area-inset-left));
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
