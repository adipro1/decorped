<script lang="ts">
  // Comparison rows: one row per company guess showing industry, country, founded and size hints.
  import { EMPLOYEES_BANDS } from '../shared/types';
  import type { Company } from '../shared/types';
  import { compareCompanies } from '../game';

  interface Props {
    guesses: readonly Company[];
    answer: Company;
  }
  let { guesses, answer }: Props = $props();

  const ARROW = {
    earlier: '⬇ earlier',
    later: '⬆ later',
    bigger: '⬆ bigger',
    smaller: '⬇ smaller',
    match: '✔',
  } as const;

  const rows = $derived(guesses.map((guess) => ({ guess, c: compareCompanies(guess, answer) })));
</script>

<table class="comparison">
  <thead>
    <tr>
      <th>Guess</th>
      <th>Industry</th>
      <th>Country</th>
      <th>Founded</th>
      <th>Size</th>
    </tr>
  </thead>
  <tbody>
    {#each rows as { guess, c } (guess.id)}
      <tr class:correct={c.correct}>
        <td>{guess.name}</td>
        <td class={c.industry === 'match' ? 'hit' : 'miss'}>{guess.industry}</td>
        <td class={c.country === 'match' ? 'hit' : 'miss'}>{guess.country}</td>
        <td class={c.founded === 'match' ? 'hit' : 'miss'}>{guess.founded} {ARROW[c.founded]}</td>
        <td class={c.size === 'match' ? 'hit' : 'miss'}>
          {EMPLOYEES_BANDS[guess.employeesBand]}
          {ARROW[c.size]}
        </td>
      </tr>
    {/each}
  </tbody>
</table>
