<script lang="ts">
  // Short confirmation message near the bottom of the screen, e.g. "Copied to clipboard".
  import { fly, fade } from 'svelte/transition';
  import { prefersReducedMotion } from './motion';

  interface Props {
    message: string;
  }
  let { message }: Props = $props();
  const y = prefersReducedMotion() ? 0 : 12;
</script>

<div class="toast" role="status" in:fly={{ y, duration: 220 }} out:fade={{ duration: 180 }}>
  {message}
</div>

<style>
  .toast {
    position: fixed;
    z-index: 50;
    bottom: calc(24px + env(safe-area-inset-bottom));
    left: 50%;
    translate: -50% 0;
    padding: 10px 16px;
    border-radius: 10px;
    background: var(--ink);
    color: var(--bg);
    font-weight: 600;
    font-size: 0.9375rem;
    box-shadow: 0 8px 24px rgb(0 0 0 / 0.2);
  }
</style>
