<script lang="ts">
  // Round 1: four plain-English meanings, one try. Shows right or wrong, then waits for the player to move on.
  import Icon from './Icon.svelte';
  import { midSentence } from './format';
  import { pop, prefersReducedMotion } from './motion';

  interface Props {
    options: readonly string[];
    correct: number;
    /** The option the player chose, or null before they answer. */
    chosen: number | null;
    onanswer: (index: number) => void;
    /** Goes on to round 2. */
    onnext: () => void;
  }
  let { options, correct, chosen, onanswer, onnext }: Props = $props();

  let next = $state<HTMLButtonElement>();
  let verdict = $state<HTMLDivElement>();
  // The chosen option is disabled once answered, so move keyboard focus to the way forward,
  // and bring the verdict and that button on screen (on a phone they sit below the fold).
  $effect(() => {
    if (chosen === null) return;
    next?.focus({ preventScroll: true });
    verdict?.scrollIntoView({
      block: 'nearest',
      behavior: prefersReducedMotion() ? 'auto' : 'smooth',
    });
  });

  function stateOf(i: number): string {
    if (chosen === null) return '';
    if (i === correct) return 'right';
    return i === chosen ? 'wrong' : 'dim';
  }
</script>

<h2 class="ask" id="meaning-ask">What does it really mean?</h2>
<div class="options" role="group" aria-labelledby="meaning-ask">
  {#each options as option, i (i)}
    <button
      type="button"
      class="option {stateOf(i)}"
      disabled={chosen !== null}
      onclick={() => onanswer(i)}
    >
      <span>{option}</span>
      {#if chosen !== null && i === correct}
        <span class="mark" in:pop><Icon name="check" size={20} /></span>
      {/if}
    </button>
  {/each}
</div>
<div class="verdict" aria-live="polite" bind:this={verdict}>
  {#if chosen !== null}
    <p class="said" in:pop>
      <i class="badge" class:ok={chosen === correct} aria-hidden="true">
        <Icon name={chosen === correct ? 'check' : 'close'} size={15} />
      </i>
      <span>
        <b>{chosen === correct ? 'Right.' : 'Not quite.'}</b>
        It means {midSentence(options[correct] ?? '')}.
      </span>
    </p>
    <button bind:this={next} type="button" class="next" onclick={onnext}>
      Next: who said it?
    </button>
  {/if}
</div>

<style>
  .options {
    display: grid;
    gap: 10px;
  }
  .option {
    min-height: 60px;
    padding: 0 20px;
    border: 2px solid var(--field-line);
    border-radius: var(--radius);
    background: var(--bg);
    font-size: 1.125rem;
    font-weight: 600;
    text-align: left;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    transition:
      background-color 0.25s ease,
      border-color 0.25s ease,
      color 0.25s ease,
      opacity 0.35s ease,
      transform 0.12s ease;
  }
  /* Only where a pointer really hovers: on touch screens a hover style sticks after a tap. */
  @media (hover: hover) {
    .option:not(:disabled):hover {
      border-color: var(--ink);
    }
  }
  .option:not(:disabled):active {
    transform: scale(0.985);
  }
  .option:disabled {
    cursor: default;
  }
  .option.right {
    background: var(--match);
    border-color: var(--match);
    color: var(--match-ink);
  }
  .option.wrong {
    background: var(--wrong-soft);
    border-color: var(--wrong);
    color: var(--wrong-ink);
    animation: shake 0.4s ease;
  }
  .option.dim {
    opacity: 0.4;
  }
  /* Same soft panel as the clue box, with the end screen's small right/wrong square. */
  .said {
    margin: var(--space-4) 0 0;
    padding: 14px 16px;
    border-radius: var(--radius);
    background: var(--soft);
    display: flex;
    align-items: flex-start;
    gap: 12px;
    font-size: 1.0625rem;
    line-height: 1.4;
  }
  .badge {
    flex: none;
    display: inline-grid;
    place-items: center;
    width: 24px;
    height: 24px;
    border-radius: 6px;
    background: var(--wrong);
    color: var(--on-wrong);
  }
  .badge.ok {
    background: var(--match);
    color: var(--match-ink);
  }
  .said b {
    font-weight: 700;
  }
  .next {
    margin-top: var(--space-4);
    width: 100%;
    min-height: 56px;
    border: 0;
    border-radius: var(--radius);
    background: var(--ink);
    color: var(--bg);
    font-size: 1.0625rem;
    font-weight: 700;
  }
  .mark {
    display: flex;
  }
  @keyframes shake {
    20%,
    60% {
      transform: translateX(-5px);
    }
    40%,
    80% {
      transform: translateX(5px);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .option.wrong {
      animation: none;
    }
  }
  /* Side by side on a short laptop screen: a little tighter, so the round fits without scrolling. */
  @media (min-width: 1100px) and (max-height: 820px) {
    :global(.split) .option {
      min-height: 50px;
    }
    :global(.split) .options {
      gap: 8px;
    }
    :global(.split) .said,
    :global(.split) .next {
      margin-top: 12px;
    }
    :global(.split) .next {
      min-height: 50px;
    }
  }
  @media (min-width: 1100px) and (max-height: 720px) {
    :global(.split) .option,
    :global(.split) .next {
      min-height: 46px;
    }
  }
</style>
