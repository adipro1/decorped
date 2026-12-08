<script lang="ts">
  // Guesses left: six dots that fill as guesses are used.
  import { MAX_COMPANY_GUESSES } from '../shared/types';
  import { countOf } from './format';

  interface Props {
    used: number;
  }
  let { used }: Props = $props();
  const left = $derived(MAX_COMPANY_GUESSES - used);
</script>

<p class="dots">
  {#each Array.from({ length: MAX_COMPANY_GUESSES }, (_v, i) => i) as i (i)}
    <i class:used={i < used} aria-hidden="true"></i>
  {/each}
  <span>{countOf(left, 'guess', 'guesses')} left</span>
</p>

<style>
  .dots {
    display: flex;
    align-items: center;
    gap: 6px;
    margin: 14px 0 0;
    font-size: 0.875rem;
    font-weight: 500;
    color: var(--muted);
  }
  i {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--line);
    transition:
      background-color 0.3s ease,
      transform 0.3s cubic-bezier(0.3, 1.6, 0.5, 1);
  }
  .used {
    background: var(--ink);
    transform: scale(1.1);
  }
  span {
    margin-left: 6px;
  }
</style>
