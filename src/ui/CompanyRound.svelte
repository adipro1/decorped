<script lang="ts">
  // Round 2: guess the company in up to 6 tries. Each miss shows hint tiles and reveals one more clue.
  import { MAX_COMPANY_GUESSES } from '../shared/types';
  import type { Company, GameState, Puzzle } from '../shared/types';
  import { compareCompanies, companyById, extraHints, visibleRevealSteps } from '../game';
  import type { ExtraHint } from '../game';
  import Autocomplete from './Autocomplete.svelte';
  import Clue from './Clue.svelte';
  import ComparisonRows from './ComparisonRows.svelte';
  import GuessDots from './GuessDots.svelte';
  import Quote from './Quote.svelte';
  import { INDUSTRY_LABELS, freshText, inCountry } from './format';
  import { rise } from './motion';

  interface Props {
    puzzle: Puzzle;
    game: GameState;
    answer: Company;
    /** True while the final guess is animating, before the end screen. */
    locked: boolean;
    onguess: (company: Company) => void;
  }
  let { puzzle, game, answer, locked, onguess }: Props = $props();

  const guesses = $derived(game.companyGuesses.map(companyById));
  const steps = $derived(game.phase === 'done' ? [] : visibleRevealSteps(game, puzzle));
  const latest = $derived(steps.at(-1));
  const lastShown = $derived(steps.length >= puzzle.revealSteps.length);
  /** Facts a guess already matched on the board: an extra hint would repeat them. */
  const known = $derived(
    new Set<ExtraHint>(
      guesses.flatMap((g) => {
        const c = compareCompanies(g, answer);
        return [
          ...(c.founded === 'match' ? (['founded'] as const) : []),
          ...(c.industry === 'match' ? (['industry'] as const) : []),
          ...(c.country === 'match' ? (['country'] as const) : []),
        ];
      }),
    ),
  );
  const hints = $derived(
    extraHints(game, puzzle, known).map((kind) =>
      kind === 'founded'
        ? `it was founded in ${answer.founded}.`
        : kind === 'industry'
          ? `the company is in ${INDUSTRY_LABELS[answer.industry].toLowerCase()}.`
          : `it is based in ${inCountry(answer.country)}.`,
    ),
  );
  const spoken = $derived(
    hints.length > 0
      ? `Extra hint: ${hints.at(-1) ?? ''}`
      : latest === undefined
        ? ''
        : `Clue ${steps.length}: ${freshText(latest, steps.at(-2), puzzle.quote)}`,
  );
  // The live region below stays on the page (outside the {#key}), and gets its text a moment after
  // round 2 opens, so screen readers announce clue 1 as well as later ones.
  let announced = $state('');
  $effect(() => {
    const text = spoken;
    const timer = setTimeout(() => (announced = text), 150);
    return () => clearTimeout(timer);
  });
</script>

<!-- Side by side (laptops): quote and clue on the left; the hint board on the right, with the guess box under it. -->
<div class="panes">
  <div class="pane">
    <Quote text={puzzle.quote} size="small" />
    {#if latest !== undefined}
      {#key steps.length}
        <div in:rise>
          <Clue
            step={latest}
            previous={steps.at(-2)}
            number={steps.length}
            total={puzzle.revealSteps.length}
            quote={puzzle.quote}
            {lastShown}
            {hints}
          />
        </div>
      {/key}
    {/if}
    <p class="sr-only" aria-live="polite">{announced}</p>
  </div>
  <div class="pane board">
    <!-- One column: the guess box comes before the board. Side by side: under it, like a word game's grid. -->
    <div class="guess">
      <h2 class="ask">Which company said it?</h2>
      <Autocomplete excludeIds={game.companyGuesses} disabled={locked} onpick={onguess} />
      <GuessDots used={game.companyGuesses.length} />
    </div>
    <ComparisonRows {guesses} {answer} slots={MAX_COMPANY_GUESSES - guesses.length} />
  </div>
</div>

<style>
  @media (min-width: 1100px) {
    :global(.split) .panes {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
      gap: clamp(40px, 5vw, 72px);
      align-items: start;
    }
    :global(.split) .board {
      display: flex;
      flex-direction: column;
    }
    /* The heading and the guesses left share a line, the input goes under them. */
    :global(.split) .guess {
      order: 1;
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      align-items: center;
      margin-top: clamp(14px, 2.6vh, 28px);
    }
    :global(.split) .guess > :global(.combo) {
      grid-column: 1 / -1;
    }
    :global(.split) .guess > :global(.dots) {
      grid-row: 1;
      grid-column: 2;
      margin: 0;
    }
    :global(.split) .guess > :global(.ask) {
      margin: 0 0 10px;
    }
    /* The board's column headings line up with the top of the quote. */
    :global(.split) .board :global(.heads) {
      margin-top: 0;
    }
  }
  /* The quote is already known from round 1: keep it smaller when the screen is short. */
  @media (min-width: 1100px) and (max-height: 820px) {
    :global(.split) .pane > :global(blockquote) {
      font-size: clamp(1.0625rem, 2.7vh, 1.375rem);
    }
    :global(.split) .guess {
      margin-top: 12px;
    }
    :global(.split) .guess > :global(.ask) {
      font-size: 1.125rem;
    }
  }
  @media (min-width: 1100px) and (max-height: 720px) {
    :global(.split) .guess {
      margin-top: 8px;
    }
    :global(.split) .guess > :global(.ask) {
      margin-bottom: 8px;
    }
  }
</style>
