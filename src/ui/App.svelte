<script lang="ts">
  // The game: header, round 1, round 2 and the end screen, for today or (practice) a past puzzle. Saves after every move.
  import type { Company, GameState } from '../shared/types';
  import {
    ADMIN_TOOLS,
    COMPANIES,
    IS_DEMO_CONTENT,
    PUZZLES,
    answerMeaning,
    anyPuzzleFromQuery,
    companyById,
    guessCompany,
    meaningAnswerUnseen,
    practiceFromQuery,
    puzzleDate,
    puzzleFor,
    puzzleNumberFor,
    randomPuzzleNumber,
    restoreGame,
    resultFor,
    skipMeaningRound,
  } from '../game';
  import {
    computeStats,
    forgetGame,
    loadGame,
    loadPracticeResults,
    loadResults,
    recordPracticeResult,
    recordResult,
    saveGame,
  } from '../share/stats';
  import type { Mode } from '../share/stats';
  import AdminPanel from './AdminPanel.svelte';
  import StatsDashboard from './StatsDashboard.svelte';
  import { COUNTING, eventsFor, send } from '../share/analytics';
  import Archive from './Archive.svelte';
  import { browserStore, clearSaved, readJson, writeJson } from '../share/storage';
  import { THEME_COLOR, loadTheme, saveTheme } from '../share/theme';
  import type { Theme } from '../share/theme';
  import { LAYOUT_SWITCH, loadLayout, otherLayout, saveLayout } from '../share/layout';
  import type { Layout } from '../share/layout';
  import CompanyRound from './CompanyRound.svelte';
  import EndScreen from './EndScreen.svelte';
  import HelpDialog from './HelpDialog.svelte';
  import Icon from './Icon.svelte';
  import { longDate } from './format';
  import MeaningRound from './MeaningRound.svelte';
  import Quote from './Quote.svelte';
  import StatsDialog from './StatsDialog.svelte';
  import Steps from './Steps.svelte';
  import { prefersReducedMotion, rise } from './motion';

  const store = browserStore();
  // Before launch day there is no puzzle yet, so show #1 as a preview.
  const today = Math.max(1, puzzleNumberFor(new Date()));
  const modeFor = (n: number): Mode => (n === today ? 'daily' : 'practice');
  // A `?puzzle=3` link (from the archive or a shared practice result) opens that past puzzle as practice.
  // With the admin tools, a link can open any puzzle, future ones included.
  const start =
    (ADMIN_TOOLS
      ? anyPuzzleFromQuery(location.search, PUZZLES.length)
      : practiceFromQuery(location.search, today, PUZZLES.length)) ?? today;
  let number = $state(start);
  const mode = $derived(modeFor(number));
  const puzzle = $derived(puzzleFor(number));
  const answer = $derived(companyById(puzzle.companyId));

  // $state.raw: the engine returns a new state object on every move, so no deep reactivity is needed.
  const COMPANY_IDS = COMPANIES.map((c) => c.id);
  let game: GameState = $state.raw(restore(start));
  // Keeps the previous screen up for a moment so the player sees the result of their last move.
  let held: GameState['phase'] | null = $state(unseenMeaning(start) ? 'meaning' : null);
  let dialog: 'help' | 'stats' | 'archive' | 'admin' | 'dashboard' | null = $state(null);
  // One visit per page load (public site only: see COUNTING).
  if (COUNTING) send('/', false);
  // First visit: let the page appear before the help sheet slides over it.
  $effect(() => {
    if (readJson<boolean>(store, 'seenHelp')) return;
    const timer = setTimeout(() => (dialog ??= 'help'), prefersReducedMotion() ? 100 : 450);
    return () => clearTimeout(timer);
  });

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

  // Laptops: side by side by default (wide screens only, see the 1100px rules), or one column.
  let layout: Layout = $state(loadLayout(store));
  const split = $derived(LAYOUT_SWITCH && layout === 'split');
  function toggleLayout(): void {
    layout = otherLayout(layout);
    saveLayout(store, layout);
  }

  const view = $derived(held ?? game.phase);
  const meaningCorrect = $derived(
    game.meaningGuess === null ? null : game.meaningGuess === puzzle.correctMeaning,
  );
  const result = $derived(resultFor(game, puzzle));

  function update(next: GameState): void {
    for (const event of eventsFor(game, next, resultFor(next, puzzle), mode === 'daily'))
      send(event, true);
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
    // Round 1 stays up, showing the right answer, until the player moves on (even across a reload).
    held = 'meaning';
    writeJson(store, `unseenMeaning:${number}`, true);
    update(answerMeaning(game, puzzle, index));
  }

  function onnext(): void {
    held = null;
    writeJson(store, `unseenMeaning:${number}`, null);
    // Round 2 starts with the quote and its first clue, at the top of the page.
    scrollTo({ top: 0, behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
  }

  /** True when round 1 of puzzle `n` was answered but the player hasn't moved on from its answer yet. */
  function unseenMeaning(n: number): boolean {
    const unseen = readJson<boolean>(store, `unseenMeaning:${n}`) === true;
    return meaningAnswerUnseen(restore(n), unseen ? n : null);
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

  /** The saved game for a puzzle, or a new one if the save no longer fits the content. */
  function restore(n: number): GameState {
    return restoreGame(loadGame(store, n, modeFor(n)), n, puzzleFor(n), COMPANY_IDS);
  }

  /** Switches to a puzzle: today's (daily) or a past one (practice), and keeps the address in step. */
  function play(n: number, fresh = false): void {
    if (fresh) forgetGame(store, n);
    held = unseenMeaning(n) ? 'meaning' : null;
    number = n;
    game = restore(n);
    history.replaceState(null, '', n === today ? location.pathname : `?puzzle=${n}`);
    scrollTo({ top: 0, behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
  }

  /** Admin: answers round 1 correctly, straight to round 2. */
  function skipRound(): void {
    update(skipMeaningRound(game, puzzle));
  }

  /** Admin: deletes everything the game saved, then starts over on today's puzzle. */
  function resetAll(): void {
    try {
      clearSaved(typeof localStorage === 'undefined' ? null : localStorage);
    } catch {
      // Storage blocked: nothing was saved.
    }
    location.replace(location.pathname);
  }

  function closeDialog(): void {
    const wasHelp = dialog === 'help';
    if (wasHelp) writeJson(store, 'seenHelp', true);
    dialog = null;
    // The help sheet opens by itself on a first visit, so there is no button to return focus to:
    // with a keyboard, go straight to the game instead of the top of the page.
    if (wasHelp && matchMedia('(pointer: fine)').matches) {
      requestAnimationFrame(() =>
        document
          .querySelector<HTMLElement>('main .option:not(:disabled), main input[role="combobox"]')
          ?.focus({ preventScroll: true }),
      );
    }
  }
</script>

{#if ADMIN_TOOLS || IS_DEMO_CONTENT}
  <div class="demo" role="note">
    <span class="long">Test version: the puzzles aren’t checked against their sources yet.</span>
    <span class="short">Test version: puzzles not checked yet</span>
    {#if ADMIN_TOOLS}
      <span class="dev">
        <button
          type="button"
          class="extra"
          onclick={() => play(randomPuzzleNumber(PUZZLES.length, number, Math.random()), true)}
        >
          Random puzzle
        </button>
        <button type="button" class="extra" onclick={() => play(number, true)}>Restart</button>
        <button type="button" class="extra" onclick={() => (dialog = 'dashboard')}>
          Player stats
        </button>
        <button type="button" onclick={() => (dialog = 'admin')}>Test tools</button>
      </span>
    {/if}
  </div>
{/if}

<header class="bar" class:split>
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
    {#if LAYOUT_SWITCH}
      <button
        type="button"
        class="icon layout"
        aria-label="Side-by-side layout"
        aria-pressed={split}
        title={split ? 'Switch to one column' : 'Switch to side by side'}
        onclick={toggleLayout}
      >
        <Icon name="columns" />
      </button>
    {/if}
  </span>
  <h1 class="logo">Decorped</h1>
  <span class="right">
    <button
      type="button"
      class="icon"
      aria-label="Past puzzles"
      onclick={() => (dialog = 'archive')}
    >
      <Icon name="calendar" />
    </button>
    <button type="button" class="icon" aria-label="Statistics" onclick={() => (dialog = 'stats')}>
      <Icon name="stats" />
    </button>
  </span>
</header>
{#if celebrating}<i class="sweep" aria-hidden="true"></i>{/if}
{#if mode === 'practice'}
  <p class="practice" role="note">
    <span>
      <b>Practice</b> · Puzzle #{number}.
      <span class="wide">Doesn’t count toward your stats.</span><span class="narrow">
        Not in your stats.
      </span>
    </span>
    <button type="button" onclick={() => play(today)}>Back to today</button>
  </p>
{/if}

<main class="col" class:split>
  {#key `${number}:${view}`}
    <div in:rise>
      {#if number === today && today > PUZZLES.length}
        <section class="all-done">
          <h2>That’s every puzzle for now</h2>
          <p>
            New real quotes are on the way. Until then, play any day you missed: past puzzles don’t
            change your stats.
          </p>
          <button type="button" class="primary" onclick={() => (dialog = 'archive')}>
            Play past puzzles
          </button>
        </section>
      {:else if view === 'done'}
        <EndScreen
          {puzzle}
          {answer}
          practice={mode === 'practice'}
          onback={() => play(today)}
          onarchive={today > 1 ? () => (dialog = 'archive') : undefined}
          {today}
          last={mode === 'daily' && number === PUZZLES.length}
          guesses={game.companyGuesses.map((id) => companyById(id))}
          {result}
          onstats={() => (dialog = 'stats')}
        />
      {:else}
        <p class="meta">Puzzle #{number} · {longDate(puzzleDate(number))}</p>
        <Steps round={view} {meaningCorrect} />
        {#if view === 'meaning'}
          <!-- Side by side (laptops): the quote on the left, the four meanings on the right. -->
          <div class="panes">
            <div class="pane quote-pane"><Quote text={puzzle.quote} /></div>
            <div class="pane">
              <MeaningRound
                options={puzzle.meaningOptions}
                correct={puzzle.correctMeaning}
                chosen={game.meaningGuess}
                {onanswer}
                {onnext}
              />
            </div>
          </div>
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
    stats={computeStats(loadResults(store), Math.min(today, PUZZLES.length))}
    today={mode === 'daily' && game.phase === 'done' && result.companySolved
      ? result.guessesUsed
      : null}
    onclose={closeDialog}
  />
{:else if dialog === 'admin'}
  <AdminPanel
    {number}
    count={PUZZLES.length}
    {today}
    {puzzle}
    {answer}
    phase={game.phase}
    onplay={(n, fresh) => play(n, fresh)}
    onrandom={() => play(randomPuzzleNumber(PUZZLES.length, number, Math.random()), true)}
    onskip={skipRound}
    onreset={resetAll}
    ondashboard={() => (dialog = 'dashboard')}
    onclose={closeDialog}
  />
{:else if dialog === 'dashboard'}
  <StatsDashboard today={Math.min(today, PUZZLES.length)} onclose={closeDialog} />
{:else if dialog === 'archive'}
  <Archive
    {today}
    count={PUZZLES.length}
    current={number}
    results={{ ...loadPracticeResults(store), ...loadResults(store) }}
    onpick={(n) => play(n)}
    onclose={closeDialog}
  />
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
  .short {
    display: none;
  }
  /* Phones: one line, and the admin panel holds Random puzzle and Restart too. */
  @media (max-width: 600px) {
    .demo {
      flex-wrap: nowrap;
      justify-content: space-between;
      text-align: left;
    }
    .long,
    .extra {
      display: none;
    }
    .short {
      display: inline;
    }
  }
  .all-done {
    padding-top: var(--space-6);
    text-align: center;
  }
  .all-done h2 {
    margin: 0 0 12px;
    font: 500 2rem/1.15 var(--serif);
  }
  .all-done p {
    margin: 0 auto 24px;
    max-width: 30rem;
    line-height: 1.5;
    color: var(--ink-soft);
  }
  .all-done .primary {
    min-height: 56px;
    padding: 0 28px;
    border: 0;
    border-radius: 999px;
    background: var(--ink);
    color: var(--bg);
    font-size: 1.0625rem;
    font-weight: 700;
  }
  .meta {
    margin: 0 0 12px;
    font-size: 0.8125rem;
    font-weight: 600;
    color: var(--muted);
  }
  .bar {
    position: relative;
    z-index: 1;
    background: var(--bg);
    height: 64px;
    /* On wide screens the icons stay near the game column instead of the far edges. */
    padding: 0 max(16px, env(safe-area-inset-right), calc(50vw - 400px)) 0
      max(16px, env(safe-area-inset-left), calc(50vw - 400px));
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
  .practice .narrow {
    display: none;
  }
  @media (max-width: 480px) {
    .practice .wide {
      display: none;
    }
    .practice .narrow {
      display: inline;
    }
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
  /* The layout switch only matters where side by side fits. */
  .layout {
    display: none;
  }
  /* Side by side: laptops and wider (1100px is the breakpoint every component's split rules use).
     Everything is sized to fit the screen without scrolling. */
  @media (min-width: 1100px) {
    .layout {
      display: grid;
    }
    .layout[aria-pressed='true'] {
      color: var(--accent);
    }
    .bar.split {
      padding-left: max(16px, calc(50vw - 590px));
      padding-right: max(16px, calc(50vw - 590px));
    }
    .col.split {
      /* Clear of the side stripes (56px left, 28px right). */
      width: min(1180px, calc(100vw - 2 * 96px));
      max-width: none;
      padding: clamp(16px, 3.5vh, 36px) 0 clamp(16px, 3vh, 32px);
    }
    .split .panes {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: clamp(40px, 5vw, 72px);
      align-items: start;
    }
    /* Round 1: the quote, large, beside the options; the question lines up with its first line. */
    .split .quote-pane :global(blockquote) {
      font-size: clamp(1.75rem, 1rem + 1.6vw, 2.375rem);
      line-height: 1.24;
    }
    .split .panes :global(.ask:first-child) {
      margin-top: 0.25rem;
    }
  }
  @media (min-width: 1100px) and (max-height: 820px) {
    .col.split {
      padding-top: clamp(12px, 2.4vh, 24px);
    }
    .split .meta {
      margin-bottom: 8px;
    }
    .split .quote-pane :global(blockquote) {
      font-size: clamp(1.5rem, 4.2vh, 2.25rem);
    }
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
