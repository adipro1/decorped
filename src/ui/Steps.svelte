<script lang="ts">
  // Two-step progress bar: round 1 (meaning) and round 2 (company). Fills smoothly as the game moves on.
  interface Props {
    /** Which round is on screen. */
    round: 'meaning' | 'company';
    /** Round 1 result once answered, otherwise null. */
    meaningCorrect: boolean | null;
  }
  let { round, meaningCorrect }: Props = $props();

  const first = $derived(meaningCorrect === null ? 'active' : meaningCorrect ? 'right' : 'wrong');
</script>

<ol class="steps" aria-label="Progress">
  <li class={first} aria-current={round === 'meaning' ? 'step' : undefined}>
    <span class="track"><span class="fill"></span></span>
    {#if meaningCorrect === null}
      1. What does it mean?
    {:else}
      Meaning {meaningCorrect ? '✓' : '✕'}
    {/if}
  </li>
  <li
    class={round === 'company' ? 'active' : ''}
    aria-current={round === 'company' ? 'step' : undefined}
  >
    <span class="track"><span class="fill"></span></span>
    2. Who said it?
  </li>
</ol>

<style>
  @media (min-width: 1100px) {
    :global(.split) .steps {
      margin-bottom: clamp(16px, 3.2vh, 32px);
    }
  }
  .steps {
    list-style: none;
    margin: 0 0 var(--space-6);
    padding: 0;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }
  li {
    display: flex;
    flex-direction: column;
    gap: 8px;
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--muted);
    transition: color 0.3s ease;
  }
  .track {
    height: 4px;
    border-radius: 2px;
    background: var(--line);
    overflow: hidden;
  }
  .fill {
    display: block;
    height: 100%;
    background: var(--ink);
    transform: scaleX(0);
    transform-origin: left;
    transition:
      transform 0.6s cubic-bezier(0.2, 0.7, 0.2, 1),
      background-color 0.3s ease;
  }
  .active,
  .right,
  .wrong {
    color: var(--ink);
  }
  .active .fill,
  .right .fill,
  .wrong .fill {
    transform: scaleX(1);
  }
  .right .fill {
    background: var(--match);
  }
  .wrong .fill {
    background: var(--wrong);
  }
</style>
