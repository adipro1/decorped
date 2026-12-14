<script lang="ts">
  // Archive: a week of puzzles as a calendar. Past days open in practice mode; arrows move a week at a time.
  import { untrack } from 'svelte';
  import type { GameResult } from '../shared/types';
  import { archiveWeek, weekHasStarted, weekOf } from '../game';
  import type { ArchiveDay } from '../game';
  import Icon from './Icon.svelte';
  import Modal from './Modal.svelte';
  import { slideWeek } from './motion';

  interface Props {
    /** Today's puzzle number. */
    today: number;
    /** How many puzzles exist: days after the last one show as not out yet. */
    count: number;
    /** The puzzle on screen now: its week opens first and its day is outlined. */
    current: number;
    /** Finished games (daily and practice) by puzzle number. */
    results: Readonly<Record<number, GameResult>>;
    onpick: (puzzleNumber: number) => void;
    onclose: () => void;
  }
  let { today, count, current, results, onpick, onclose }: Props = $props();

  const MONTHS = [
    'January',
    'February',
    'March',
    'April',
    'May',
    'June',
    'July',
    'August',
    'September',
    'October',
    'November',
    'December',
  ];
  const WEEKDAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

  let week = $state(untrack(() => weekOf(current)));
  let dir = $state(1);
  const days = $derived(archiveWeek(week, today, (n) => results[n], count));
  const canBack = $derived(weekHasStarted(week - 1, today));
  const canForward = $derived(weekHasStarted(week + 1, today));

  const month = (d: ArchiveDay): string => MONTHS[d.date.month - 1] ?? '';
  /* The week's first and last day; the dash between them is set in the markup so its spacing is exact. */
  const range = $derived.by((): [string, string] => {
    const first = days[0];
    const last = days[days.length - 1];
    if (!first || !last) return ['', ''];
    return first.date.month === last.date.month
      ? [String(first.date.day), `${last.date.day} ${month(last)}`]
      : [`${first.date.day} ${month(first)}`, `${last.date.day} ${month(last)}`];
  });

  function go(step: number): void {
    dir = step;
    week += step;
  }

  function describe(d: ArchiveDay): string {
    const when = `${WEEKDAYS[d.weekday] ?? ''} ${d.date.day} ${month(d)}, puzzle ${d.puzzleNumber}`;
    const what = {
      found: `found in ${d.guesses ?? 0}`,
      missed: 'not found',
      unplayed: 'not played yet',
      future: 'not out yet',
    }[d.status];
    return `${when}${d.isToday ? ', today' : ''}: ${what}`;
  }
</script>

<Modal title="Past puzzles" {onclose}>
  {#snippet children(close)}
    <p class="lead">
      Choose a day to play it. Past days are practice: they don’t change your stats.
    </p>
    <div class="nav">
      <button
        type="button"
        class="arrow"
        aria-label="Previous week"
        disabled={!canBack}
        onclick={() => go(-1)}
      >
        <Icon name="left" />
      </button>
      <div class="stack" aria-live="polite">
        {#key week}
          <p class="range" in:slideWeek={{ dir }} out:slideWeek={{ dir, out: true }}>
            {range[0]}<span class="dash" class:wide={range[0].includes(' ')}>–</span>{range[1]}
          </p>
        {/key}
      </div>
      <button
        type="button"
        class="arrow"
        aria-label="Next week"
        disabled={!canForward}
        onclick={() => go(1)}
      >
        <Icon name="right" />
      </button>
    </div>

    <div class="stack">
      {#key week}
        <ol class="week" in:slideWeek={{ dir }} out:slideWeek={{ dir, out: true }}>
          {#each days as d (d.puzzleNumber)}
            <li>
              <button
                type="button"
                class="day {d.status}"
                class:today={d.isToday}
                class:current={d.puzzleNumber === current}
                disabled={d.status === 'future'}
                aria-label={describe(d)}
                aria-current={d.puzzleNumber === current ? 'true' : undefined}
                onclick={() => {
                  close();
                  onpick(d.puzzleNumber);
                }}
              >
                <small>{(WEEKDAYS[d.weekday] ?? '').slice(0, 3)}</small>
                <b>{d.date.day}</b>
                <span class="mark" aria-hidden="true">
                  {#if d.status === 'found'}
                    <Icon name="check" size={14} />
                  {:else if d.status === 'missed'}
                    <Icon name="close" size={14} />
                  {:else if d.isToday}
                    Today
                  {/if}
                </span>
              </button>
            </li>
          {/each}
        </ol>
      {/key}
    </div>

    <ul class="legend" aria-hidden="true">
      <li><i class="found"></i>Found</li>
      <li><i class="missed"></i>Not found</li>
      <li><i></i>Not played</li>
    </ul>
  {/snippet}
</Modal>

<style>
  .lead {
    margin: 0 0 18px;
    font-size: 0.9375rem;
    color: var(--muted);
  }
  .nav {
    display: grid;
    grid-template-columns: 40px 1fr 40px;
    align-items: center;
    margin-bottom: 12px;
  }
  /* Old and new week share one grid cell, so they cross over without the dialog changing height. */
  .stack {
    display: grid;
    overflow: hidden;
  }
  .stack > :global(*) {
    grid-area: 1 / 1;
  }
  .range {
    margin: 0;
    text-align: center;
    font-weight: 700;
    font-size: 1.0625rem;
  }
  .dash {
    margin: 0 0.14em;
  }
  .dash.wide {
    margin: 0 0.3em;
  }
  .arrow {
    width: 40px;
    height: 40px;
    border: 0;
    border-radius: 10px;
    background: transparent;
    display: grid;
    place-items: center;
    transition: background-color 0.15s ease;
  }
  /* Only where a pointer really hovers: on touch screens a hover style sticks after a tap. */
  @media (hover: hover) {
    .arrow:hover:not(:disabled) {
      background: var(--soft);
    }
  }
  .arrow:disabled {
    color: var(--line-strong);
    cursor: default;
  }
  .week {
    list-style: none;
    margin: 0;
    /* Room for the current-day ring, which the sliding stack would otherwise clip. */
    padding: 5px;
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 6px;
  }
  .day {
    position: relative;
    width: 100%;
    padding: 8px 0 6px;
    border: 0;
    border-radius: 10px;
    background: var(--bg);
    box-shadow: inset 0 0 0 2px var(--line-strong);
    display: grid;
    justify-items: center;
    gap: 1px;
    transition: transform 0.12s ease;
  }
  .day:active:not(:disabled) {
    transform: scale(0.95);
  }
  .day small {
    font-size: 0.72rem;
    font-weight: 600;
    opacity: 0.8;
  }
  .day b {
    font-size: 1.25rem;
    line-height: 1.2;
  }
  .mark {
    height: 14px;
    display: grid;
    place-items: center;
    font-size: 0.62rem;
    font-weight: 700;
  }
  .found {
    background: var(--match);
    color: var(--match-ink);
    box-shadow: none;
  }
  .missed {
    background: var(--miss);
    color: var(--miss-ink);
    box-shadow: none;
  }
  .today {
    box-shadow: inset 0 0 0 2.5px var(--ink);
  }
  .future {
    background: var(--future-bg);
    color: var(--future-ink);
    box-shadow: inset 0 0 0 1.5px var(--line);
    cursor: default;
  }
  /* Past day you are on (today has its own outline; a future day, open only through Test tools, gets none): a short bar under the tile, like a selected tab, so it can't be mistaken for a focus ring. */
  .current:not(.today, .future)::after {
    content: '';
    position: absolute;
    left: 30%;
    right: 30%;
    bottom: -7px;
    height: 3px;
    border-radius: 2px;
    background: var(--accent);
    pointer-events: none;
  }
  /* The smallest phones: tighter tiles so the date numbers keep their size. */
  @media (max-width: 360px) {
    .week {
      gap: 4px;
    }
    .day small {
      font-size: 0.64rem;
    }
    .day b {
      font-size: 1.125rem;
    }
  }
  .legend {
    list-style: none;
    margin: 16px 0 0;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    gap: 6px 16px;
    font-size: 0.8125rem;
    color: var(--muted);
  }
  .legend li {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .legend i {
    width: 12px;
    height: 12px;
    border-radius: 3px;
    box-shadow: inset 0 0 0 1.5px var(--line-strong);
  }
  .legend i.found,
  .legend i.missed {
    box-shadow: none;
  }
</style>
