<script lang="ts">
  // End screen: the company, what it really meant, the full quote with its source, share button and next-puzzle countdown.
  import type { Company, GameResult, Puzzle } from '../shared/types';
  import { MAX_COMPANY_GUESSES } from '../shared/types';
  import { compareCompanies, puzzleNumberFor } from '../game';
  import { shareText } from '../share/shareText';
  import { SHARE_EVENT, send } from '../share/analytics';
  import Icon from './Icon.svelte';
  import {
    formatCountdown,
    hintKinds,
    isGenericExplanation,
    midSentence,
    msUntilNextPuzzle,
    sourceSite,
    startsMidSentence,
  } from './format';
  import { rise } from './motion';

  interface Props {
    puzzle: Puzzle;
    answer: Company;
    /** The companies guessed, in order, for the small replay of the game. */
    guesses: readonly Company[];
    result: GameResult;
    onstats: () => void;
    /** A past puzzle played from the archive: no countdown, and a way back to today. */
    practice?: boolean;
    onback?: () => void;
    /** Today's game only: opens the archive ("Missed a day?"). */
    onarchive?: (() => void) | undefined;
    /** Today's puzzle number when the page loaded: once the clock passes midnight, a newer one is out. */
    today: number;
    /** The newest puzzle there is: no countdown, because no next one is scheduled yet. */
    last?: boolean;
  }
  let {
    puzzle,
    answer,
    guesses,
    result,
    onstats,
    practice = false,
    onback,
    onarchive,
    today,
    last = false,
  }: Props = $props();

  const text = $derived(
    shareText(
      result,
      location.origin +
        import.meta.env.BASE_URL +
        (practice ? `?puzzle=${result.puzzleNumber}` : ''),
      practice,
    ),
  );
  const meaning = $derived(puzzle.meaningOptions[puzzle.correctMeaning] ?? '');
  const replay = $derived(guesses.map((g) => hintKinds(compareCompanies(g, answer))));
  const score = $derived(
    `${result.companySolved ? result.guessesUsed : 'X'}/${MAX_COMPANY_GUESSES}`,
  );
  const date = $derived(
    new Date(`${puzzle.date}T12:00:00`).toLocaleDateString('en-GB', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    }),
  );

  let left = $state(msUntilNextPuzzle(new Date()));
  const isReady = (start: number): boolean => puzzleNumberFor(new Date()) > start;
  let ready = $state(false);
  $effect(() => {
    const start = today;
    ready = isReady(start);
    const timer = setInterval(() => {
      left = msUntilNextPuzzle(new Date());
      ready = isReady(start);
    }, 1000);
    return () => clearInterval(timer);
  });
  let showText = $state(false);
  /** True for a moment after the result was copied: the Share button says so itself. */
  let copied = $state(false);

  // The game screen this replaces is gone, so move keyboard and screen-reader focus to the result.
  let heading = $state<HTMLHeadingElement>();
  $effect(() => {
    heading?.focus({ preventScroll: true });
  });

  async function share(): Promise<void> {
    send(SHARE_EVENT, true);
    // Phones get the system share sheet; computers copy to the clipboard.
    if (navigator.share && matchMedia('(pointer: coarse)').matches) {
      try {
        await navigator.share({ text });
        return;
      } catch (error) {
        if (error instanceof DOMException && error.name === 'AbortError') return;
      }
    }
    try {
      await navigator.clipboard.writeText(text);
      copied = true;
      setTimeout(() => (copied = false), 1600);
    } catch {
      showText = true;
    }
  }
</script>

<section class="end">
  <!-- Side by side (laptops): who said it and the quote on the left, the result on the right. -->
  <div class="pane info">
    <p class="kick" in:rise>
      {practice ? 'Practice · ' : ''}{result.companySolved
        ? `Puzzle #${result.puzzleNumber}: found in ${result.guessesUsed} of ${MAX_COMPANY_GUESSES}`
        : `Puzzle #${result.puzzleNumber}: not found this time`}
    </p>
    <h2 bind:this={heading} tabindex="-1" in:rise={{ delay: 80 }}>{answer.name}</h2>
    <p class="sub" in:rise={{ delay: 160 }}>said it, and it meant <b>{midSentence(meaning)}</b>.</p>

    {#if !isGenericExplanation(puzzle.meaningExplained)}
      <p class="explained" in:rise={{ delay: 200 }}>{puzzle.meaningExplained}</p>
    {/if}

    <figure in:rise={{ delay: 260 }}>
      <blockquote>“{startsMidSentence(puzzle.quote) ? '…' : ''}{puzzle.quote}”</blockquote>
      <figcaption>
        Source:
        <a href={puzzle.sourceUrl} target="_blank" rel="noopener noreferrer">
          {puzzle.sourceTitle}
        </a>{#if sourceSite(puzzle.sourceUrl)}&nbsp;({sourceSite(puzzle.sourceUrl)}){/if}, {date}
      </figcaption>
    </figure>
  </div>

  <div class="pane outcome">
    <div class="results" in:rise={{ delay: 340 }}>
      <div>
        <b>Meaning</b>
        <span class="val">
          <i class="mark" class:ok={result.meaningCorrect}>
            <Icon name={result.meaningCorrect ? 'check' : 'close'} size={15} />
          </i>
          {result.meaningCorrect ? 'Right' : 'Wrong'}
        </span>
      </div>
      <div>
        <b>Company</b>
        <span class="val">
          <span class="replay" aria-hidden="true">
            {#each replay as kinds, r (r)}
              <span class="row">
                {#each kinds as kind, i (i)}<i class="cell {kind}"></i>{/each}
              </span>
            {/each}
          </span>
          <span class="sr-only">
            {result.companySolved
              ? `found in ${result.guessesUsed} of ${MAX_COMPANY_GUESSES} guesses`
              : 'not found'}
          </span>
          <span aria-hidden="true">{score}</span>
        </span>
      </div>
      {#if guesses.length > 0}
        <p class="tried">Your guesses: {guesses.map((g) => g.name).join(', ')}</p>
      {/if}
    </div>

    <div class="actions" in:rise={{ delay: 420 }}>
      <button type="button" class="primary" onclick={share}>
        <Icon name={copied ? 'check' : 'share'} size={20} />{copied ? 'Copied!' : 'Share result'}
      </button>
      <span class="sr-only" aria-live="polite">
        {copied ? 'Result copied to the clipboard' : ''}
      </span>
      {#if practice}
        <button type="button" class="secondary" onclick={onback}>Back to today</button>
      {:else}
        <button type="button" class="secondary" onclick={onstats}>See stats</button>
      {/if}
    </div>
    {#if showText}
      <textarea class="share-text" readonly rows="4" aria-label="Share text">{text}</textarea>
    {/if}
    {#if !practice}
      <p class="next" in:rise={{ delay: 480 }}>
        {#if last}
          That was the last puzzle for now. New ones are on the way.
        {:else if !ready}
          Next puzzle in <b>{formatCountdown(left)}</b>
        {:else}
          A new puzzle is ready. <button
            type="button"
            class="link"
            onclick={() => location.reload()}
          >
            Play it
          </button>
        {/if}
      </p>
      {#if onarchive}
        <p class="more" in:rise={{ delay: 520 }}>
          Missed a day? <button type="button" class="link" onclick={onarchive}>
            Play past puzzles
          </button>
        </p>
      {/if}
    {/if}
  </div>
</section>

<style>
  /* One column: the panes are just groups, laid out by .end itself. */
  .pane {
    display: contents;
  }
  @media (min-width: 1100px) {
    :global(.split) .end {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: clamp(40px, 5vw, 72px);
      align-items: center;
      padding-top: 0;
      min-height: min(60vh, 560px);
    }
    :global(.split) .pane {
      display: flex;
      flex-direction: column;
      align-items: center;
    }
    :global(.split) figure {
      margin-top: clamp(20px, 3.5vh, 40px);
    }
    :global(.split) .results {
      margin-top: 0;
    }
  }
  .end {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding-top: var(--space-4);
  }
  .kick {
    margin: 0;
    font-weight: 600;
    color: var(--muted);
  }
  h2 {
    outline: none;
    margin: 10px 0 0;
    font-family: var(--serif);
    font-weight: 500;
    font-size: clamp(2.5rem, 1.6rem + 4vw, 3.75rem);
    line-height: 1.02;
    letter-spacing: -0.025em;
    text-wrap: balance;
  }
  .sub {
    margin: 12px 0 0;
    font-size: 1.125rem;
    color: var(--ink-soft);
  }
  figure {
    margin: var(--space-6) 0 0;
  }
  blockquote {
    margin: 0;
    font-family: var(--serif);
    font-size: clamp(1.25rem, 1.05rem + 0.8vw, 1.5rem);
    line-height: 1.34;
    text-wrap: pretty;
  }
  figcaption {
    margin-top: 14px;
    font-size: 0.9375rem;
    line-height: 1.6;
    color: var(--muted);
  }
  figcaption a {
    color: var(--ink);
  }
  .results {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 12px;
    margin-top: var(--space-6);
  }
  .explained {
    max-width: 34rem;
    margin: 12px auto 0;
    font-size: 1.0625rem;
    line-height: 1.5;
    color: var(--ink);
  }
  .tried {
    flex-basis: 100%;
    margin: 0;
    text-align: center;
    font-size: 0.875rem;
    color: var(--muted);
  }
  .results > div {
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-width: 150px;
    padding: 14px 22px;
    border-radius: var(--radius);
    background: var(--soft);
  }
  .results b {
    display: block;
    margin-bottom: 4px;
    font-size: 0.8125rem;
    font-weight: 600;
    color: var(--muted);
  }
  .val {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    white-space: nowrap;
    font-size: 1.375rem;
    font-weight: 700;
    letter-spacing: -0.01em;
  }
  .mark {
    display: inline-grid;
    place-items: center;
    width: 24px;
    height: 24px;
    border-radius: 6px;
    background: var(--wrong);
    color: var(--on-wrong);
  }
  .mark.ok {
    background: var(--match);
    color: var(--match-ink);
  }
  /* One row of four small tiles per guess, in the hint colours. */
  .replay {
    display: grid;
    gap: 4px;
    margin-right: 6px;
  }
  .row {
    display: flex;
    gap: 4px;
  }
  .cell {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    background: var(--miss);
  }
  .cell.match {
    background: var(--match);
  }
  .cell.dir {
    background: var(--dir);
  }
  .more {
    margin: 12px 0 0;
    font-size: 0.9375rem;
    color: var(--muted);
  }
  .actions {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 10px;
    margin-top: var(--space-5);
  }
  .actions button {
    height: 54px;
    padding: 0 30px;
    border-radius: 999px;
    font-size: 1.0625rem;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    gap: 10px;
    transition:
      transform 0.12s ease,
      background-color 0.2s ease;
  }
  .actions button:active {
    transform: scale(0.97);
  }
  .primary {
    border: 0;
    background: var(--ink);
    color: var(--bg);
  }
  .secondary {
    border: 2px solid var(--line-strong);
    background: var(--bg);
  }
  /* Only where a pointer really hovers: on touch screens a hover style sticks after a tap. */
  @media (hover: hover) {
    .secondary:hover {
      border-color: var(--ink);
    }
  }
  .share-text {
    margin-top: 14px;
    width: min(320px, 100%);
    padding: 10px;
    border: 1px solid var(--line-strong);
    border-radius: 8px;
    font: inherit;
    resize: none;
  }
  .next {
    margin: 18px 0 0;
    color: var(--muted);
    font-size: 0.9375rem;
  }
  .next b {
    color: var(--ink);
    font-variant-numeric: tabular-nums;
  }
  .link {
    border: 0;
    /* A bigger tap area without moving the text: padding cancelled by a negative margin. */
    padding: 10px 6px;
    margin: -10px -6px;
    background: none;
    color: var(--ink);
    font-weight: 700;
    text-decoration: underline;
  }
  @media (max-width: 560px) {
    .results,
    .actions,
    .actions button {
      width: 100%;
      justify-content: center;
    }
    .results > div {
      flex: 1;
      min-width: 0;
      padding: 14px 12px;
    }
    .val {
      font-size: 1.125rem;
    }
  }
</style>
