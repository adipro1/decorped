<script lang="ts">
  // The newest reveal step: a longer exact excerpt of the announcement, with company and product names hidden.
  import { splitMasked } from './format';

  interface Props {
    step: string;
    number: number;
    total: number;
  }
  let { step, number, total }: Props = $props();
  const parts = $derived(splitMasked(step));
</script>

<aside class="clue" aria-live="polite">
  <b>Clue {number} of {total}</b>
  <p>
    {#each parts as part, i (i)}
      {#if part.hidden}<span class="mask" aria-label="hidden {part.text}">
          {part.text}
        </span>{:else}{part.text}{/if}
    {/each}
  </p>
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
  .mask {
    background: var(--redact);
    color: transparent;
    border-radius: 3px;
    padding: 0 3px;
    user-select: none;
  }
</style>
