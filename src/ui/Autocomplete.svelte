<script lang="ts">
  // Company autocomplete input: type to filter names and aliases, click a suggestion or press Enter for the top one.
  // TODO (issue #4): arrow-key navigation, Escape to close, ARIA combobox roles.
  import type { Company } from '../shared/types';
  import { searchCompanies } from '../game';

  interface Props {
    excludeIds: readonly string[];
    onpick: (company: Company) => void;
  }
  let { excludeIds, onpick }: Props = $props();

  let query = $state('');
  const matches = $derived(
    searchCompanies(query)
      .filter((c) => !excludeIds.includes(c.id))
      .slice(0, 8),
  );

  function pick(company: Company): void {
    query = '';
    onpick(company);
  }

  function onkeydown(event: KeyboardEvent): void {
    const first = matches[0];
    if (event.key === 'Enter' && first) pick(first);
  }
</script>

<div class="autocomplete">
  <!-- svelte-ignore a11y_autofocus -->
  <input
    type="text"
    placeholder="Type a company…"
    autocomplete="off"
    aria-label="Guess the company"
    bind:value={query}
    {onkeydown}
    autofocus
  />
  <ul class="suggestions">
    {#each matches as company (company.id)}
      <li><button type="button" onclick={() => pick(company)}>{company.name}</button></li>
    {/each}
  </ul>
</div>
