<script lang="ts">
  // Company autocomplete (ARIA combobox): type to filter names and aliases, arrows to move, Enter to guess, Escape to close.
  import type { Company } from '../shared/types';
  import { searchCompanies } from '../game';
  import { rise } from './motion';

  interface Props {
    excludeIds: readonly string[];
    disabled?: boolean;
    onpick: (company: Company) => void;
  }
  let { excludeIds, disabled = false, onpick }: Props = $props();

  let query = $state('');
  let active = $state(0);
  let open = $state(false);
  let input = $state<HTMLInputElement>();
  let list = $state<HTMLUListElement>();
  /** True while typing on a touch screen: the on-screen keyboard is up and covers the lower part of the page. */
  let typing = $state(false);

  const touch = (): boolean => matchMedia('(pointer: coarse)').matches;

  /** Scrolls just enough that the input and its suggestions sit above the on-screen keyboard. */
  function keepAboveKeyboard(): void {
    const view = window.visualViewport;
    if (!typing || !view || !input) return;
    const top = input.getBoundingClientRect().top - view.offsetTop;
    const bottom = (list ?? input).getBoundingClientRect().bottom - view.offsetTop;
    const by = Math.min(bottom - view.height + 12, top - 12);
    if (by > 0) window.scrollBy({ top: by, behavior: 'smooth' });
  }

  $effect(() => {
    const view = window.visualViewport;
    if (!typing || !view) return;
    view.addEventListener('resize', keepAboveKeyboard);
    return () => view.removeEventListener('resize', keepAboveKeyboard);
  });

  $effect(() => {
    // Re-check when the list appears or changes length.
    void [showList, matches.length];
    if (typing) requestAnimationFrame(keepAboveKeyboard);
  });

  const matches = $derived(
    searchCompanies(query)
      .filter((c) => !excludeIds.includes(c.id))
      .slice(0, 6),
  );
  const showList = $derived(open && query.trim() !== '');
  const activeId = $derived(showList ? matches[active]?.id : undefined);

  $effect(() => {
    // Only grab focus where it won't pop up a phone keyboard uninvited.
    if (matchMedia('(pointer: fine)').matches) input?.focus();
  });

  function pick(company: Company): void {
    query = '';
    active = 0;
    open = false;
    // On a touch screen, close the keyboard so the result of the guess is visible.
    if (touch()) input?.blur();
    else input?.focus();
    onpick(company);
  }

  function onkeydown(event: KeyboardEvent): void {
    if (event.key === 'ArrowDown' && matches.length > 0) {
      open = true;
      active = (active + 1) % matches.length;
      event.preventDefault();
    } else if (event.key === 'ArrowUp' && matches.length > 0) {
      active = (active - 1 + matches.length) % matches.length;
      event.preventDefault();
    } else if (event.key === 'Enter') {
      const choice = matches[active];
      if (choice && showList) pick(choice);
      event.preventDefault();
    } else if (event.key === 'Escape') {
      open = false;
    }
  }

  /** Splits a name around the first match of the query so the typed part can be bold. */
  function highlight(name: string): [string, string, string] {
    const q = query.trim().toLowerCase();
    const at = q ? name.toLowerCase().indexOf(q) : -1;
    if (at < 0) return [name, '', ''];
    return [name.slice(0, at), name.slice(at, at + q.length), name.slice(at + q.length)];
  }
</script>

<div class="combo" class:typing>
  <input
    bind:this={input}
    bind:value={query}
    {onkeydown}
    oninput={() => {
      open = true;
      active = 0;
    }}
    onfocus={() => {
      open = true;
      typing = touch();
    }}
    onblur={() => {
      open = false;
      typing = false;
    }}
    {disabled}
    type="text"
    role="combobox"
    aria-label="Company name"
    aria-autocomplete="list"
    aria-expanded={showList}
    aria-controls="company-list"
    aria-activedescendant={activeId ? `company-${activeId}` : undefined}
    placeholder="Type a company name"
    autocomplete="off"
    autocapitalize="off"
    spellcheck="false"
    enterkeyhint="go"
  />
  {#if showList}
    <ul
      bind:this={list}
      id="company-list"
      role="listbox"
      aria-label="Matching companies"
      transition:rise={{ duration: 160 }}
    >
      {#each matches as company, i (company.id)}
        {@const [before, hit, after] = highlight(company.name)}
        <!-- Keyboard use goes through the combobox input (arrows + Enter), as the ARIA combobox pattern expects. -->
        <!-- svelte-ignore a11y_click_events_have_key_events -->
        <li
          id="company-{company.id}"
          role="option"
          aria-selected={i === active}
          class:active={i === active}
          onmousedown={(e) => e.preventDefault()}
          onclick={() => pick(company)}
          onmousemove={() => (active = i)}
        >
          {before}<b>{hit}</b>{after}
        </li>
      {:else}
        <li class="empty" role="option" aria-selected="false" aria-disabled="true">
          No company matches “{query.trim()}”
        </li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .combo {
    position: relative;
  }
  /* Room below, so the page can scroll the input up above the on-screen keyboard. */
  .combo.typing {
    margin-bottom: 50vh;
  }
  input {
    width: 100%;
    height: 58px;
    padding: 0 18px;
    border: 2px solid var(--line-strong);
    border-radius: var(--radius);
    background: var(--bg);
    color: var(--ink);
    font: 500 1.125rem var(--sans);
    outline: none;
    transition: border-color 0.2s ease;
  }
  input::placeholder {
    color: var(--muted);
  }
  input:focus {
    border-color: var(--ink);
  }
  input:disabled {
    opacity: 0.5;
  }
  ul {
    position: absolute;
    z-index: 10;
    top: calc(100% + 6px);
    left: 0;
    right: 0;
    margin: 0;
    padding: 6px;
    list-style: none;
    background: var(--surface);
    border: 1px solid var(--surface-line);
    border-radius: var(--radius);
    box-shadow: 0 16px 40px rgb(0 0 0 / 0.14);
  }
  li {
    padding: 12px 14px;
    border-radius: 6px;
    font-size: 1.0625rem;
    cursor: pointer;
  }
  li b {
    font-weight: 700;
  }
  .active {
    background: var(--surface-hover);
  }
  .empty {
    color: var(--muted);
    cursor: default;
  }
</style>
