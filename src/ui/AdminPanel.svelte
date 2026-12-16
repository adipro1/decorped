<script lang="ts">
  // Admin panel (dev and demo builds only): jump to any puzzle, pick a random one, restart, skip round 1, peek at the answer, reset saved data.
  import type { Company, GamePhase, Puzzle } from '../shared/types';
  import Modal from './Modal.svelte';

  interface Props {
    /** The puzzle on screen. */
    number: number;
    /** How many puzzles there are. */
    count: number;
    /** Today's puzzle number: its games count toward the stats, all others are practice. */
    today: number;
    puzzle: Puzzle;
    answer: Company;
    phase: GamePhase;
    /** Opens puzzle `n`; `fresh` forgets its saved game first. */
    onplay: (n: number, fresh: boolean) => void;
    onrandom: () => void;
    onskip: () => void;
    onreset: () => void;
    /** Opens the player stats dashboard. */
    ondashboard: () => void;
    onclose: () => void;
  }
  let {
    number,
    count,
    today,
    puzzle,
    answer,
    phase,
    onplay,
    onrandom,
    onskip,
    onreset,
    ondashboard,
    onclose,
  }: Props = $props();

  let showAnswer = $state(false);
  let confirmReset = $state(false);
  const numbers = $derived(Array.from({ length: count }, (_v, i) => i + 1));
</script>

<Modal title="Test tools" {onclose}>
  {#snippet children(close)}
    <p class="lead">
      Puzzle #{number} of {count}
      {#if number === today}· today’s puzzle{:else}· practice{/if}
      · {puzzle.verified ? 'verified' : 'not verified yet'}
    </p>

    <div class="row">
      <button
        type="button"
        onclick={() => {
          onrandom();
          close();
        }}
      >
        Random puzzle
      </button>
      <button
        type="button"
        onclick={() => {
          onplay(number, true);
          close();
        }}
      >
        Restart this puzzle
      </button>
      <button
        type="button"
        disabled={phase !== 'meaning'}
        onclick={() => {
          onskip();
          close();
        }}
      >
        Skip round 1
      </button>
    </div>

    <h3>Players</h3>
    <div class="row">
      <button type="button" onclick={ondashboard}>Player stats</button>
    </div>

    <h3>Go to puzzle</h3>
    <div class="numbers">
      {#each numbers as n (n)}
        <button
          type="button"
          aria-pressed={n === number}
          onclick={() => {
            onplay(n, false);
            close();
          }}
        >
          {n}
        </button>
      {/each}
    </div>

    <h3>Answer</h3>
    {#if showAnswer}
      <dl class="answer">
        <dt>Meaning</dt>
        <dd>{puzzle.meaningOptions[puzzle.correctMeaning]}</dd>
        <dt>Company</dt>
        <dd>{answer.name}</dd>
        <dt>Source</dt>
        <dd>
          <a href={puzzle.sourceUrl} target="_blank" rel="noopener noreferrer">
            {puzzle.sourceTitle}
          </a>
          ({puzzle.date})
        </dd>
      </dl>
    {:else}
      <div class="row">
        <button type="button" onclick={() => (showAnswer = true)}>Show answer</button>
      </div>
    {/if}

    <h3>Saved data</h3>
    <div class="row">
      {#if confirmReset}
        <button type="button" class="danger" onclick={onreset}>Yes, delete everything</button>
        <button type="button" onclick={() => (confirmReset = false)}>Cancel</button>
      {:else}
        <button type="button" onclick={() => (confirmReset = true)}>
          Reset stats and saved games
        </button>
      {/if}
    </div>
  {/snippet}
</Modal>

<style>
  .lead {
    margin: 0 0 16px;
    color: var(--muted);
  }
  h3 {
    margin: 20px 0 8px;
    font-size: 0.875rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted);
  }
  .row,
  .numbers {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  button {
    min-height: 40px;
    padding: 0 14px;
    border: 1px solid var(--line-strong);
    border-radius: 8px;
    background: var(--bg);
    color: var(--ink);
    font-weight: 600;
  }
  button:disabled {
    opacity: 0.4;
    cursor: default;
  }
  .numbers button {
    min-width: 40px;
    padding: 0 8px;
  }
  button[aria-pressed='true'] {
    background: var(--ink);
    border-color: var(--ink);
    color: var(--bg);
  }
  .danger {
    border-color: var(--wrong);
    color: var(--wrong-ink);
    background: var(--wrong-soft);
  }
  .answer {
    margin: 0;
    display: grid;
    grid-template-columns: auto 1fr;
    gap: 6px 14px;
  }
  .answer dt {
    color: var(--muted);
  }
  .answer dd {
    margin: 0;
    font-weight: 600;
  }
  .answer a {
    color: var(--accent);
  }
</style>
