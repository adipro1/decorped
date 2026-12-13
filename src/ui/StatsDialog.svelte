<script lang="ts">
  // Stats dialog: games played, how often the company was found, streaks and the guess distribution.
  import type { Stats } from '../share/stats';
  import Modal from './Modal.svelte';
  import { countOf } from './format';
  import { grow } from './motion';

  interface Props {
    stats: Stats;
    /** Guesses used in today's game if it was won, to highlight that bar. */
    today: number | null;
    onclose: () => void;
  }
  let { stats, today, onclose }: Props = $props();

  const winRate = $derived(stats.played === 0 ? 0 : Math.round((stats.wins / stats.played) * 100));
  const most = $derived(Math.max(1, ...stats.guessDistribution));
  const numbers = $derived([
    { value: stats.played, label: 'Played' },
    { value: stats.played === 0 ? '–' : `${winRate}%`, label: 'Found' },
    { value: stats.currentStreak, label: 'Streak' },
    { value: stats.maxStreak, label: 'Best streak' },
  ]);
</script>

<Modal title="Statistics" {onclose}>
  <dl class="numbers">
    {#each numbers as n (n.label)}
      <div>
        <dt>{n.label}</dt>
        <dd>{n.value}</dd>
      </div>
    {/each}
  </dl>
  {#if stats.played > 0}
    <p class="meaning">
      Meaning right in {stats.meaningCorrect} of {countOf(stats.played, 'game')}
    </p>
  {/if}
  <h3>Company found in</h3>
  {#if stats.wins === 0}
    <p class="empty">Find a company to start your chart.</p>
  {:else}
    <ol class="dist">
      {#each stats.guessDistribution as count, i (i)}
        <li>
          <span class="n">{i + 1}</span>
          <span class="track">
            <span
              class="bar"
              class:today={today === i + 1}
              style:width="{Math.max(8, (count / most) * 100)}%"
              in:grow={{ delay: 120 + i * 50 }}
            >
              {count}
            </span>
          </span>
        </li>
      {/each}
    </ol>
  {/if}
</Modal>

<style>
  .numbers {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin: 0;
    text-align: center;
  }
  .numbers div {
    display: flex;
    flex-direction: column;
  }
  .numbers dt {
    order: 2;
  }
  dd {
    margin: 0;
    font-size: 2rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
  }
  dt {
    font-size: 0.8125rem;
    color: var(--muted);
    font-weight: 500;
  }
  .meaning {
    margin: 16px 0 0;
    text-align: center;
    font-size: 0.9375rem;
    color: var(--muted);
  }
  h3 {
    margin: 24px 0 10px;
    font-size: 1rem;
  }
  .empty {
    margin: 0;
    color: var(--muted);
  }
  .dist {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 6px;
  }
  .dist li {
    display: grid;
    grid-template-columns: 16px 1fr;
    gap: 8px;
    align-items: center;
    font-size: 0.875rem;
    font-weight: 600;
  }
  .track {
    display: block;
  }
  .bar {
    display: block;
    min-width: 28px;
    padding: 3px 8px;
    border-radius: 4px;
    background: var(--miss);
    color: var(--ink);
    text-align: right;
  }
  .bar.today {
    background: var(--match);
    color: var(--match-ink);
  }
</style>
