<script lang="ts">
  // Round 2: guess the company in up to 6 tries. Each miss shows hint tiles and reveals one more clue.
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
<h2 class="ask">Which company said it?</h2>
<Autocomplete excludeIds={game.companyGuesses} disabled={locked} onpick={onguess} />
<GuessDots used={game.companyGuesses.length} />
<ComparisonRows {guesses} {answer} />
