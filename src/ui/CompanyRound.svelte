<script lang="ts">
  // Round 2: guess the company in up to 6 tries. Each miss shows hint tiles and reveals one more clue.
  import type { Company, GameState, Puzzle } from '../shared/types';
  import { companyById, visibleRevealSteps } from '../game';
  import Autocomplete from './Autocomplete.svelte';
  import Clue from './Clue.svelte';
  import ComparisonRows from './ComparisonRows.svelte';
  import GuessDots from './GuessDots.svelte';
  import Quote from './Quote.svelte';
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
      />
    </div>
  {/key}
{/if}
<h2 class="ask">Which company said it?</h2>
<Autocomplete excludeIds={game.companyGuesses} disabled={locked} onpick={onguess} />
<GuessDots used={game.companyGuesses.length} />
<ComparisonRows {guesses} {answer} />
