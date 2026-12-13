<script lang="ts">
  // The newest reveal step: a longer exact excerpt of the announcement, with company and product names hidden.
  // Text that is new in this step is shown at full strength; what was already shown is greyed out, and folded away on phones.
  import { clueParts, type CluePart } from './format';

  interface Props {
    step: string;
    /** The step shown before this one, if any: its text is marked as already read. */
    previous: string | undefined;
    number: number;
    total: number;
    /** The day's quote: highlighted inside the clue, so players see which part they already read. */
    quote: string;
  }
  let { step, previous, number, total, quote }: Props = $props();

  /** Consecutive parts grouped by whether they are new in this step. */
  const runs = $derived(
    clueParts(step, previous, quote).reduce<{ fresh: boolean; parts: CluePart[] }[]>(
      (acc, part) => {
        const last = acc.at(-1);
        if (last && last.fresh === part.fresh) last.parts.push(part);
        else acc.push({ fresh: part.fresh, parts: [part] });
        return acc;
      },
      [],
    ),
  );
  const hasOld = $derived(runs.some((run) => !run.fresh));
  /** What screen readers hear when the clue appears: only the new text. */
  const spoken = $derived(
    runs
      .filter((run) => run.fresh)
      .flatMap((run) => run.parts.map((p) => (p.hidden ? `hidden ${p.text}` : p.text)))
      .join('')
      .trim(),
  );
  let open = $state(false);
</script>

<aside class="clue" class:open aria-label="Clue {number} of {total}">
  <b>Clue {number} of {total}</b>
  <!-- prettier-ignore -->
  <p>{#each runs as run, r (r)}{#if !run.fresh}<span class="gap" aria-hidden="true">… </span>{/if}<span class:old={!run.fresh}>{#each run.parts as part, i (i)}{#if part.hidden}<span class="mask" aria-label="hidden {part.text}">{part.text}</span>{:else if part.seen}<span class="seen">{part.text}</span>{:else}{part.text}{/if}{/each}</span>{/each}</p>
  {#if hasOld}
    <button type="button" class="more" aria-expanded={open} onclick={() => (open = !open)}>
      {open ? 'Show only the new part' : 'Show the whole clue'}
    </button>
  {/if}
  <span class="sr-only" aria-live="polite">Clue {number}: {spoken}</span>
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
  /* Already shown in an earlier clue. */
  .old {
    color: var(--muted);
  }
  .gap {
    display: none;
    color: var(--muted);
  }
  /* The day's quote, already read above: a soft yellow marker, same font. */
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
    display: none;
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
  /* Phones: show only the new part, with "…" where earlier text was, so the guess box stays near the top. */
  @media (max-width: 600px) {
    .clue:not(.open) .old {
      display: none;
    }
    .clue:not(.open) .gap {
      display: inline;
    }
    .more {
      display: inline-block;
    }
  }
</style>
