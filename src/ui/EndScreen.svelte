<script lang="ts">
  // End screen: the company, what it really meant, the full quote with its source, share button and next-puzzle countdown.
  import type { Company, GameResult, Puzzle } from '../shared/types';
  import { MAX_COMPANY_GUESSES } from '../shared/types';
  import { shareText } from '../share/shareText';
  import Icon from './Icon.svelte';
  import { formatCountdown, msUntilNextPuzzle } from './format';
  import { rise } from './motion';

  interface Props {
    puzzle: Puzzle;
    answer: Company;
    result: GameResult;
    onstats: () => void;
    ontoast: (message: string) => void;
  }
  let { puzzle, answer, result, onstats, ontoast }: Props = $props();

  const text = $derived(shareText(result, location.origin + import.meta.env.BASE_URL));
  const meaning = $derived(puzzle.meaningOptions[puzzle.correctMeaning] ?? '');
  const squares = $derived(
    '🟥'.repeat(result.companySolved ? result.guessesUsed - 1 : result.guessesUsed) +
      (result.companySolved ? '🟩' : ''),
  );
  const date = $derived(
    new Date(`${puzzle.date}T12:00:00`).toLocaleDateString('en-GB', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    }),
  );

  let left = $state(msUntilNextPuzzle(new Date()));
  $effect(() => {
    const timer = setInterval(() => (left = msUntilNextPuzzle(new Date())), 1000);
    return () => clearInterval(timer);
  });
  let showText = $state(false);

  async function share(): Promise<void> {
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
      ontoast('Copied to clipboard');
    } catch {
      showText = true;
    }
  }
</script>

<section class="end">
  <p class="kick" in:rise>
    {result.companySolved
      ? `Puzzle ${result.puzzleNumber}: found in ${result.guessesUsed} of ${MAX_COMPANY_GUESSES}`
      : `Puzzle ${result.puzzleNumber}: out of guesses`}
  </p>
  <h1 in:rise={{ delay: 80 }}>{answer.name}</h1>
  <p class="sub" in:rise={{ delay: 160 }}>said it, and it meant <b>{meaning.toLowerCase()}</b>.</p>

  <figure in:rise={{ delay: 260 }}>
    <blockquote>“{puzzle.quote}”</blockquote>
    <figcaption>
      {puzzle.meaningExplained}
      <br />
      <a href={puzzle.sourceUrl} target="_blank" rel="noopener noreferrer">{puzzle.sourceTitle}</a>, {date}
    </figcaption>
  </figure>

  <div class="results" in:rise={{ delay: 340 }}>
    <div><b>Meaning</b><span>{result.meaningCorrect ? '✅ Right' : '❌ Wrong'}</span></div>
    <div>
      <b>Company</b><span>
        {squares}
        {result.companySolved ? result.guessesUsed : 'X'}/{MAX_COMPANY_GUESSES}
      </span>
    </div>
  </div>

  <div class="actions" in:rise={{ delay: 420 }}>
    <button type="button" class="primary" onclick={share}>
      <Icon name="share" size={20} />Share result
    </button>
    <button type="button" class="secondary" onclick={onstats}>See stats</button>
  </div>
  {#if showText}
    <textarea class="share-text" readonly rows="4" aria-label="Share text">{text}</textarea>
  {/if}
  <p class="next" in:rise={{ delay: 480 }}>
    {#if left > 1000}
      Next puzzle in <b>{formatCountdown(left)}</b>
    {:else}
      A new puzzle is ready. <button type="button" class="link" onclick={() => location.reload()}>
        Play it
      </button>
    {/if}
  </p>
</section>

<style>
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
  h1 {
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
  .results div {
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
  .results span {
    white-space: nowrap;
    font-size: 1.375rem;
    font-weight: 700;
    letter-spacing: -0.01em;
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
  .secondary:hover {
    border-color: var(--ink);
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
    padding: 0;
    background: none;
    color: var(--ink);
    font-weight: 700;
    text-decoration: underline;
  }
  @media (max-width: 560px) {
    .actions,
    .actions button {
      width: 100%;
      justify-content: center;
    }
    .results div {
      flex: 1;
      min-width: 0;
      padding: 14px 12px;
    }
    .results span {
      font-size: 1.125rem;
    }
  }
</style>
