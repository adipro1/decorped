<script lang="ts">
  // The newest reveal step: a longer exact excerpt of the announcement, with company and product names hidden.
  // Text that is new in this step is shown at full strength; what was already shown is greyed out, and folded away on phones.
  import { clueParts, type CluePart } from './format';

  /** "[quote above]" plus the quote's own closing punctuation, so the sentence around it still reads. */
  function folded(text: string): { trail: string } {
    const match = /[.,;:!?…]+$/.exec(text.trim());
    return { trail: match ? match[0] : '' };
  }

  interface Props {
    step: string;
    /** The step shown before this one, if any: its text is marked as already read. */
    previous: string | undefined;
    number: number;
    total: number;
    /** The day's quote: highlighted inside the clue, so players see which part they already read. */
    quote: string;
    /** This is the final article clue: further misses give extra hints instead. */
    lastShown: boolean;
    /** Extra hints given after the article clues ran out, as full sentences. */
    hints: readonly string[];
  }
  let { step, previous, number, total, quote, lastShown, hints }: Props = $props();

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
  /** A "…" stands in for an old run on phones, unless the text next to it already ends or starts with one. */
  function needsGap(r: number): boolean {
    const before = runs[r - 1]?.parts.at(-1)?.text.trimEnd() ?? '';
    const own = runs[r]?.parts[0]?.text.trimStart() ?? '';
    return !before.endsWith('…') && !own.startsWith('…');
  }
  let open = $state(false);
</script>

<aside class="clue" class:open aria-label="Clue {number} of {total}">
  <b>Clue {number} of {total}</b>
  <!-- prettier-ignore -->
  <p>{#each runs as run, r (r)}{#if !run.fresh && needsGap(r)}<span class="gap" aria-hidden="true">… </span>{/if}<span class:old={!run.fresh}>{#each run.parts as part, i (i)}{#if part.hidden}<span class="mask" aria-hidden="true">{part.text}</span><span class="sr-only">[hidden {part.text}]</span>{:else if part.seen}<span class="seen full">{part.text}</span><span class="short" aria-hidden="true"><span class="chip">quote above</span>{folded(part.text).trail}</span>{:else}{part.text}{/if}{/each}</span>{/each}</p>
  {#if hasOld || runs.some((run) => run.parts.some((part) => part.seen))}
    <button type="button" class="more" aria-expanded={open} onclick={() => (open = !open)}>
      {open ? 'Show only the new part' : 'Show the whole clue'}
    </button>
  {/if}
  {#each hints as hint (hint)}
    <p class="hint"><b>Extra hint:</b> {hint}</p>
  {/each}
  {#if lastShown && hints.length === 0}
    <p class="last">That’s the whole article. Each miss from now on gives an extra hint.</p>
  {/if}
</aside>

<style>
  .clue {
    margin-top: var(--space-4);
    padding: 14px 16px;
    border-radius: var(--radius);
    background: var(--soft);
  }
  .clue > b {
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
  .short {
    display: none;
  }
  .chip {
    padding: 1px 6px;
    border-radius: 3px;
    background: var(--marker);
    font-size: 0.875em;
    font-weight: 600;
  }
  .hint {
    margin: 10px 0 0;
    line-height: 1.45;
  }
  .hint b {
    font-weight: 700;
  }
  /* The quote inside text already shown: keep it marked but readable on the marker colour. */
  .old .seen {
    color: var(--ink-soft);
  }
  .last {
    margin-top: 8px;
    font-size: 0.875rem;
    color: var(--muted);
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
  /* Side by side (laptops) folds the clue like phones do, so round 2 fits on the screen. */
  @media (min-width: 1100px) {
    :global(.split) .clue:not(.open) .old,
    :global(.split) .clue:not(.open) .full {
      display: none;
    }
    :global(.split) .clue:not(.open) .gap,
    :global(.split) .clue:not(.open) .short {
      display: inline;
    }
    :global(.split) .more {
      display: inline-block;
    }
  }
  @media (max-width: 600px) {
    .clue:not(.open) .old {
      display: none;
    }
    .clue:not(.open) .gap {
      display: inline;
    }
    /* Clue 1 holds the whole quote, which is right above it: fold it to a short marker. */
    .clue:not(.open) .full {
      display: none;
    }
    .clue:not(.open) .short {
      display: inline;
    }
    .more {
      display: inline-block;
    }
  }
  @media (min-width: 1100px) and (max-height: 820px) {
    :global(.split) .clue {
      margin-top: 14px;
      padding: 10px 14px;
      font-size: 0.9375rem;
    }
    :global(.split) .hint {
      margin-top: 6px;
    }
  }
</style>
