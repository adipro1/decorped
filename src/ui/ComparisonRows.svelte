<script lang="ts">
  // Comparison rows: one row per company guess with industry, country, founded and size hints. New rows flip in.
  import type { Company, Comparison } from '../shared/types';
  import { compareCompanies } from '../game';
  import { BAND_SHORT, INDUSTRY_LABELS, countryName, hasLongWord, withSoftBreaks } from './format';
  import { untrack } from 'svelte';
  import { FLIP_STAGGER, flip } from './motion';

  interface Props {
    guesses: readonly Company[];
    answer: Company;
    /** Empty slots drawn after the rows in the side-by-side layout, so the whole board is visible. */
    slots?: number;
  }
  let { guesses, answer, slots = 0 }: Props = $props();

  interface Tile {
    value: string;
    note: string;
    kind: 'match' | 'miss' | 'dir';
  }

  function tiles(guess: Company, c: Comparison): Tile[] {
    const same = (ok: boolean, value: string): Tile =>
      ok ? { value, note: 'match', kind: 'match' } : { value, note: 'no match', kind: 'miss' };
    const founded: Tile =
      c.founded === 'match'
        ? { value: String(guess.founded), note: 'match', kind: 'match' }
        : {
            value: String(guess.founded),
            note: c.founded === 'later' ? 'later ↑' : 'earlier ↓',
            kind: 'dir',
          };
    const size: Tile =
      c.size === 'match'
        ? { value: BAND_SHORT[guess.employeesBand], note: 'match', kind: 'match' }
        : {
            value: BAND_SHORT[guess.employeesBand],
            note: c.size === 'bigger' ? 'bigger ↑' : 'smaller ↓',
            kind: 'dir',
          };
    return [
      same(c.industry === 'match', INDUSTRY_LABELS[guess.industry]),
      same(c.country === 'match', countryName(guess.country)),
      founded,
      size,
    ];
  }

  function describe(guess: Company, c: Comparison): string {
    if (c.correct) return `${guess.name}: correct.`;
    const founded =
      c.founded === 'match'
        ? `was also founded in ${guess.founded}`
        : `was founded ${c.founded === 'earlier' ? 'before' : 'after'} ${guess.founded}`;
    const parts = [
      c.industry === 'match' ? 'is in the same industry' : 'is in a different industry',
      c.country === 'match' ? 'the same country' : 'a different country',
      founded,
      c.size === 'match' ? 'and is the same size' : `and is ${c.size} than ${guess.name}`,
    ];
    return `${guess.name}: not it. The answer ${parts.join(', ')}.`;
  }

  let list = $state<HTMLUListElement>();
  let shown = untrack(() => guesses.length);

  $effect(() => {
    // A new guess: bring its row into view (on a phone it can land below the fold).
    const count = rows.length;
    if (count > shown && list?.lastElementChild) {
      const smooth = !matchMedia('(prefers-reduced-motion: reduce)').matches;
      list.lastElementChild.scrollIntoView({
        block: 'nearest',
        behavior: smooth ? 'smooth' : 'auto',
      });
    }
    shown = count;
  });

  const rows = $derived(
    guesses.map((guess) => {
      const c = compareCompanies(guess, answer);
      return { guess, c, tiles: tiles(guess, c), label: describe(guess, c) };
    }),
  );
</script>

<!-- Screen readers hear each new guess's result; the rows themselves are read on demand. -->
<p class="sr-only" aria-live="polite">{rows.at(-1)?.label ?? ''}</p>

{#if rows.length > 0 || slots > 0}
  <div class="grid heads" class:bare={rows.length === 0} aria-hidden="true">
    <span class="nm"></span><span>Industry</span><span>Country</span><span>Founded</span><span>
      Staff
    </span>
  </div>
  <ul class="rows" aria-label="Your guesses" bind:this={list}>
    {#each rows as row (row.guess.id)}
      <li class="grid" class:correct={row.c.correct} aria-label={row.label}>
        <span class="nm" aria-hidden="true">{row.guess.name}</span>
        {#each row.tiles as tile, i (i)}
          <!-- |global: the row is new, not this inner list, so the flip must not be skipped. -->
          <span
            class="tile {tile.kind}"
            style:--i={i}
            aria-hidden="true"
            in:flip|global={{ delay: i * FLIP_STAGGER }}
          >
            <b class:long={hasLongWord(tile.value)} class:words={tile.value.includes(' ')}>
              {withSoftBreaks(tile.value)}
            </b><small>
              {tile.note}
            </small>
          </span>
        {/each}
      </li>
    {/each}
    {#each Array.from({ length: slots }, (_, s) => s) as s (s)}
      <li class="grid slot" aria-hidden="true">
        <span class="nm"></span><i></i><i></i><i></i><i></i>
      </li>
    {/each}
  </ul>
{/if}

<style>
  /* Empty slots and headings over an empty board: only in the side-by-side layout. */
  .slot,
  .heads.bare {
    display: none;
  }
  .slot i {
    min-height: 56px;
    border-radius: 6px;
    box-shadow: inset 0 0 0 1.5px var(--line);
  }
  @media (min-width: 1100px) {
    :global(.split) .slot,
    :global(.split) .heads.bare {
      display: grid;
    }
  }
  .grid {
    display: grid;
    grid-template-columns: minmax(0, 1.3fr) repeat(4, minmax(0, 1fr));
    gap: 6px;
    align-items: center;
  }
  .heads {
    margin: var(--space-5) 0 8px;
    font-size: 0.8125rem;
    font-weight: 600;
    color: var(--muted);
    text-align: center;
  }
  .rows {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 6px;
  }
  .nm {
    font-weight: 600;
    line-height: 1.2;
    overflow-wrap: anywhere;
  }
  .tile {
    min-height: 56px;
    padding: 6px 4px;
    border-radius: 6px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    line-height: 1.15;
    backface-visibility: hidden;
    /* Lets a long word size itself to the tile (cqi below), whatever the screen width. */
    container-type: inline-size;
  }
  .tile b {
    max-width: 100%;
    font-size: 0.9375rem;
    font-weight: 700;
    /* Last resort on the narrowest phones: break a long word at its soft hyphen rather than spill out. */
    hyphens: manual;
    overflow-wrap: break-word;
  }
  /* A word like "Entertainment" shrinks to fit the tile's width at any screen size, down to 10px. */
  .tile b.long {
    font-size: clamp(0.75rem, 12.5cqi, 0.9375rem);
  }
  .tile small {
    font-size: 0.78rem;
    font-weight: 600;
  }
  .miss {
    background: var(--miss);
    color: var(--miss-ink);
  }
  .match {
    background: var(--match);
    color: var(--match-ink);
  }
  .dir {
    background: var(--dir);
    color: var(--match-ink);
  }
  /* Win: once the last tile has flipped, the row hops tile by tile. */
  .correct .tile {
    animation: hop 0.42s cubic-bezier(0.3, 0, 0.3, 1) calc(var(--win-at) + var(--i) * 70ms);
    --win-at: 860ms;
  }
  @keyframes hop {
    40% {
      transform: translateY(-10px);
    }
    70% {
      transform: translateY(1px);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .correct .tile {
      animation: none;
    }
  }
  @media (max-width: 560px) {
    .grid {
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }
    .heads .nm {
      display: none;
    }
    .rows .nm {
      grid-column: 1 / -1;
      margin-top: 8px;
    }
    .tile b {
      font-size: clamp(0.75rem, 3.6vw, 0.875rem);
    }
  }
  @media (min-width: 1100px) and (max-height: 820px) {
    :global(.split) .tile,
    :global(.split) .slot i {
      min-height: 48px;
      padding-top: 4px;
      padding-bottom: 4px;
    }
    :global(.split) .heads {
      margin-bottom: 6px;
    }
  }
  /* Side by side: "Social media" stays on one line, so every row is the same height. */
  @media (min-width: 1100px) {
    :global(.split) .tile b.words {
      white-space: nowrap;
      font-size: clamp(0.6875rem, 12cqi, 0.9375rem);
    }
  }
  /* Small laptop screens (about 650px tall inside the browser): the board and the guess box under it still fit. */
  @media (min-width: 1100px) and (max-height: 720px) {
    :global(.split) .tile,
    :global(.split) .slot i {
      min-height: 42px;
      padding-top: 3px;
      padding-bottom: 3px;
      line-height: 1.15;
    }
    :global(.split) .rows {
      gap: 4px;
    }
    :global(.split) .grid {
      gap: 5px;
    }
  }
</style>
