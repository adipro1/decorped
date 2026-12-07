<script lang="ts">
  // Stats dialog: games played, win rate, streaks and the guess distribution.
  import type { Stats } from '../share/stats';

  interface Props {
    stats: Stats;
    onclose: () => void;
  }
  let { stats, onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  const winRate = $derived(stats.played === 0 ? 0 : Math.round((stats.wins / stats.played) * 100));

  $effect(() => {
    dialog?.showModal();
  });
</script>

<dialog bind:this={dialog} class="stats" {onclose}>
  <h2>Statistics</h2>
  <ul>
    <li>Played: {stats.played}</li>
    <li>Company found: {winRate}%</li>
    <li>Meaning correct: {stats.meaningCorrect}</li>
    <li>Current streak: {stats.currentStreak}</li>
    <li>Best streak: {stats.maxStreak}</li>
  </ul>
  <h3>Guesses</h3>
  <ol>
    {#each stats.guessDistribution as count, i (i)}
      <li>{count}</li>
    {/each}
  </ol>
  <button type="button" onclick={() => dialog?.close()}>Close</button>
</dialog>
