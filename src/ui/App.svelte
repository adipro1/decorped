<script lang="ts">
  // Today's game: renders round 1, round 2 and the end screen, and saves progress after every move.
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
  import Autocomplete from './Autocomplete.svelte';
  import ComparisonRows from './ComparisonRows.svelte';
  import EndScreen from './EndScreen.svelte';
  import StatsDialog from './StatsDialog.svelte';

  const store = browserStore();
  // Before launch day there is no puzzle yet, so show #1 as a preview.
  const today = Math.max(1, puzzleNumberFor(new Date()));
  const puzzle = puzzleFor(today);
  const answer = companyById(puzzle.companyId);

  // $state.raw: the engine returns a new state object on every move, so no deep reactivity is needed.
  let game: GameState = $state.raw(loadGame(store, today) ?? newGame(today));
  let statsOpen = $state(false);

  const guesses = $derived(game.companyGuesses.map(companyById));
  const revealSteps = $derived(visibleRevealSteps(game, puzzle));
  const meaningCorrect = $derived(game.meaningGuess === puzzle.correctMeaning);
  const correctMeaningText = puzzle.meaningOptions[puzzle.correctMeaning] ?? '';

  function update(next: GameState): void {
    game = next;
    saveGame(store, next);
    if (next.phase === 'done') recordResult(store, resultFor(next, puzzle));
  }
</script>

{#if IS_DEMO_CONTENT}
  <div class="demo-banner" role="note">
    Demo content: these puzzles are placeholders, not real quotes.
  </div>
{/if}

<header>
  <h1>{GAME_NAME} #{today}</h1>
  <button type="button" onclick={() => (statsOpen = true)}>Stats</button>
</header>

{#if game.phase !== 'done'}
  <blockquote class="quote">“{puzzle.quote}”</blockquote>
{/if}

{#if game.phase === 'meaning'}
  <section>
    <h2>Round 1: What really happened?</h2>
    <div class="options">
      {#each puzzle.meaningOptions as option, i (i)}
        <button type="button" onclick={() => update(answerMeaning(game, puzzle, i))}>
          {option}
        </button>
      {/each}
    </div>
  </section>
{:else}
  <p class={meaningCorrect ? 'hit' : 'miss'}>
    {meaningCorrect ? `✅ ${correctMeaningText}` : `❌ It was: ${correctMeaningText}`}
  </p>

  {#if game.phase === 'company'}
    <section>
      <h2>Round 2: Who said it?</h2>
      <p>Guess {game.companyGuesses.length + 1} of {MAX_COMPANY_GUESSES}</p>
      <Autocomplete
        excludeIds={game.companyGuesses}
        onpick={(company) => update(guessCompany(game, puzzle, company.id))}
      />
      {#if guesses.length > 0}
        <ComparisonRows {guesses} {answer} />
      {/if}
      {#if revealSteps.length > 0}
        <ol class="reveal">
          {#each revealSteps as step, i (i)}
            <li>{step}</li>
          {/each}
        </ol>
      {/if}
    </section>
  {:else}
    <ComparisonRows {guesses} {answer} />
    <EndScreen
      {puzzle}
      {answer}
      result={resultFor(game, puzzle)}
      onstats={() => (statsOpen = true)}
    />
  {/if}
{/if}

{#if statsOpen}
  <StatsDialog
    stats={computeStats(loadResults(store), today)}
    onclose={() => (statsOpen = false)}
  />
{/if}
