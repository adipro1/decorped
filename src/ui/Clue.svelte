<script lang="ts">
  // The newest reveal step: a longer exact excerpt of the announcement, with company and product names hidden.
  import { splitClue } from './format';

  interface Props {
    step: string;
    number: number;
    total: number;
    /** The day's quote: highlighted inside the clue, so players see which part they already read. */
    quote: string;
  }
  let { step, number, total, quote }: Props = $props();
  const parts = $derived(splitClue(step, quote));

  // On phones a long clue is cut to a few lines, so the guess box stays close to the top.
  let text = $state<HTMLParagraphElement>();
  let open = $state(false);
  let cut = $state(false);
  $effect(() => {
    void parts;
    if (!text) return;
    const measure = (): void => {
      if (text && !open) cut = text.scrollHeight > text.clientHeight + 1;
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(text);
    return () => observer.disconnect();
  });
</script>

<aside class="clue" aria-live="polite">
  <b>Clue {number} of {total}</b>
  <p bind:this={text} class:open>
    {#each parts as part, i (i)}
      {#if part.hidden}<span class="mask" aria-label="hidden {part.text}">
          {part.text}
        </span>{:else if part.seen}<span class="seen">{part.text}</span>{:else}{part.text}{/if}
    {/each}
  </p>
  {#if cut || open}
    <button type="button" class="more" aria-expanded={open} onclick={() => (open = !open)}>
      {open ? 'Show less' : 'Show the whole clue'}
    </button>
  {/if}
</aside>

<style>
  .clue {
    margin-top: var(--space-4);
    padding: 14px 16px;
    border-radius: var(--radius);
    background: var(--soft);
  }
  b {
    display: block;
    margin-bottom: 2px;
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--muted);
  }
  p {
    margin: 0;
    line-height: 1.5;
  }
  /* The day's quote, already read above: a soft yellow marker, same font, full contrast. */
  .seen {
    padding: 1px 2px;
    border-radius: 3px;
    background: var(--marker);
    box-decoration-break: clone;
    -webkit-box-decoration-break: clone;
  }
  .mask {
    background: var(--redact);
    color: transparent;
    border-radius: 3px;
    padding: 0 3px;
    user-select: none;
  }
  .more {
    margin-top: 6px;
    padding: 6px 0;
    border: 0;
    background: none;
    color: var(--ink);
    font: inherit;
    font-size: 0.875rem;
    font-weight: 600;
    text-decoration: underline;
    text-underline-offset: 3px;
  }
  @media (max-width: 600px) {
    p:not(.open) {
      display: -webkit-box;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 5;
      line-clamp: 5;
      overflow: hidden;
    }
  }
</style>
