<script lang="ts">
  // Preview dashboard: how many people visit and play the public site, per puzzle, read from GoatCounter's public counts.
  import {
    GOATCOUNTER,
    PRACTICE_EVENT,
    SHARE_EVENT,
    counterUrl,
    freshEnd,
    parseCount,
    puzzleEvents,
    summarize,
  } from '../share/analytics';
  import type { PuzzleSummary } from '../share/analytics';
  import Modal from './Modal.svelte';

  interface Props {
    /** Today's puzzle number: the table shows #1 up to today, newest first. */
    today: number;
    onclose: () => void;
  }
  let { today, onclose }: Props = $props();

  type Problem = 'off' | 'offline';
  class CountError extends Error {
    problem: Problem;
    constructor(problem: Problem) {
      super(problem);
      this.problem = problem;
    }
  }

  /** One public count. A path nobody sent yet answers 404: that is 0. */
  async function read(path: string, since?: string): Promise<number> {
    let response: Response;
    try {
      // no-store: the browser would otherwise keep GoatCounter's answer for 4 hours.
      response = await fetch(counterUrl(path, since, end), {
        credentials: 'omit',
        cache: 'no-store',
      });
    } catch {
      throw new CountError('offline');
    }
    if (response.status === 404) return 0;
    if (response.status === 403) throw new CountError('off');
    if (!response.ok) throw new CountError('offline');
    const body: unknown = await response.json();
    return parseCount(
      typeof body === 'object' && body !== null && 'count' in body ? body.count : 0,
    );
  }

  /** Runs the reads a few at a time, so GoatCounter isn't sent 70 requests at once. */
  async function inTurns<T>(jobs: (() => Promise<T>)[], width = 6): Promise<T[]> {
    const out: T[] = new Array<T>(jobs.length);
    let next = 0;
    const worker = async (): Promise<void> => {
      while (next < jobs.length) {
        const i = next++;
        const job = jobs[i];
        if (job) out[i] = await job();
      }
    };
    await Promise.all(Array.from({ length: Math.min(width, jobs.length) }, worker));
    return out;
  }

  interface Dashboard {
    visitsToday: number;
    visitsWeek: number;
    visitsAll: number;
    shares: number;
    practice: number;
    puzzles: { n: number; summary: PuzzleSummary; guesses: number[] }[];
  }

  let end = '';
  async function load(): Promise<Dashboard> {
    end = freshEnd(new Date());
    const utcToday = new Date().toISOString().slice(0, 10);
    const [visitsToday, visitsWeek, visitsAll, shares, practice] = await Promise.all([
      read('/', utcToday),
      read('/', 'week'),
      read('/'),
      read(SHARE_EVENT),
      read(PRACTICE_EVENT),
    ]);
    const numbers = Array.from({ length: today }, (_v, i) => today - i);
    const puzzles = await inTurns(
      numbers.map((n) => async () => {
        const e = puzzleEvents(n);
        const [right = 0, wrong = 0, failed = 0, ...solved] = await inTurns(
          [e.right, e.wrong, e.failed, ...e.solved].map((p) => () => read(p)),
          3,
        );
        return { n, summary: summarize({ right, wrong, failed, solved }), guesses: solved };
      }),
      2,
    );
    return { visitsToday, visitsWeek, visitsAll, shares, practice, puzzles };
  }

  let attempt = $state(0);
  const data = $derived.by(() => {
    void attempt;
    return load();
  });

  const fmt = (n: number): string => n.toLocaleString('en-GB');
  const pct = (n: number | null): string => (n === null ? '–' : `${n}%`);
  const host = GOATCOUNTER.replace('https://', '');
</script>

<Modal title="Player stats" wide {onclose}>
  {#await data}
    <p class="note" aria-live="polite">Loading the counts…</p>
  {:then d}
    <dl class="tiles">
      <div>
        <dt>Visits today</dt>
        <dd>{fmt(d.visitsToday)}</dd>
      </div>
      <div>
        <dt>Last 7 days</dt>
        <dd>{fmt(d.visitsWeek)}</dd>
      </div>
      <div>
        <dt>All time</dt>
        <dd>{fmt(d.visitsAll)}</dd>
      </div>
      <div>
        <dt>Results shared</dt>
        <dd>{fmt(d.shares)}</dd>
      </div>
    </dl>

    <h3>Daily puzzles</h3>
    <div class="scroll">
      <table>
        <thead>
          <tr>
            <th scope="col">Puzzle</th>
            <th scope="col">Played</th>
            <th scope="col">Meaning right</th>
            <th scope="col">Company found</th>
            <th scope="col">Average guesses</th>
            <th scope="col" class="dist-head">Found in 1–6 guesses</th>
          </tr>
        </thead>
        <tbody>
          {#each d.puzzles as p (p.n)}
            {@const most = Math.max(1, ...p.guesses)}
            <tr class:today={p.n === today}>
              <th scope="row">#{p.n}{p.n === today ? ' (today)' : ''}</th>
              <td>{fmt(p.summary.played)}</td>
              <td>{pct(p.summary.meaningRight)}</td>
              <td>
                {pct(p.summary.solveRate)}
                {#if p.summary.finished > 0}<span class="of">
                    of {fmt(p.summary.finished)}
                  </span>{/if}
              </td>
              <td>{p.summary.averageGuesses ?? '–'}</td>
              <td>
                <span class="dist" aria-label="Found in 1 to 6 guesses: {p.guesses.join(', ')}">
                  {#each p.guesses as count, i (i)}
                    <i style:height="{Math.max(2, (count / most) * 100)}%" title="{i + 1}: {count}"
                    ></i>
                  {/each}
                </span>
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p class="note">
      Practice games finished (past puzzles): {fmt(d.practice)}. Only the public site is counted: no
      cookies, nothing about who the player is. These numbers are at most 10 minutes old. For
      referrers, countries and devices, open
      <a href={GOATCOUNTER} target="_blank" rel="noopener noreferrer">{host}</a>.
    </p>
  {:catch error}
    <div class="problem">
      {#if error instanceof CountError && error.problem === 'off'}
        <p>
          GoatCounter won’t share the counts yet. In GoatCounter go to <b>Settings</b>, turn on
          <b>Allow adding visitor counts on your website</b>, and save.
        </p>
      {:else}
        <p>
          The counts couldn’t be loaded from <b>{host}</b>. If the GoatCounter account isn’t made
          yet, make it with the code <b>decorped</b>. Otherwise check the connection or an ad
          blocker.
        </p>
      {/if}
      <button type="button" onclick={() => attempt++}>Try again</button>
    </div>
  {/await}
</Modal>

<style>
  .tiles {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin: 0;
  }
  .tiles div {
    display: flex;
    flex-direction: column;
    padding: 12px 14px;
    border-radius: 8px;
    background: var(--surface);
  }
  .tiles dt {
    order: 2;
    font-size: 0.8125rem;
    color: var(--muted);
    font-weight: 500;
  }
  .tiles dd {
    margin: 0;
    font-size: 1.75rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
  }
  h3 {
    margin: 24px 0 8px;
    font-size: 1rem;
  }
  .scroll {
    overflow-x: auto;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9375rem;
    font-variant-numeric: tabular-nums;
  }
  th,
  td {
    padding: 8px 10px;
    border-bottom: 1px solid var(--line);
    text-align: right;
    white-space: nowrap;
  }
  thead th {
    font-size: 0.8125rem;
    font-weight: 600;
    color: var(--muted);
    vertical-align: bottom;
  }
  th:first-child {
    text-align: left;
  }
  tbody th {
    font-weight: 600;
  }
  tr.today th,
  tr.today td {
    background: var(--surface);
  }
  .of {
    margin-left: 4px;
    font-size: 0.8125rem;
    color: var(--muted);
  }
  .dist-head {
    text-align: left;
  }
  .dist {
    display: flex;
    align-items: flex-end;
    gap: 3px;
    height: 22px;
  }
  .dist i {
    width: 10px;
    border-radius: 2px 2px 0 0;
    background: var(--match);
  }
  .note {
    margin: 16px 0 0;
    font-size: 0.875rem;
    color: var(--muted);
  }
  .note a {
    color: var(--accent);
  }
  .problem p {
    margin: 0 0 14px;
  }
  .problem button {
    min-height: 40px;
    padding: 0 14px;
    border: 1px solid var(--line-strong);
    border-radius: 8px;
    background: var(--bg);
    color: var(--ink);
    font-weight: 600;
  }
  @media (max-width: 560px) {
    .tiles {
      grid-template-columns: repeat(2, 1fr);
    }
  }
</style>
