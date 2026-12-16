<script lang="ts">
  // Modal dialog shell: native <dialog> with an animated open and close, closes on Escape, backdrop click or ✕.
  import type { Snippet } from 'svelte';
  import Icon from './Icon.svelte';
  import { prefersReducedMotion } from './motion';

  interface Props {
    title: string;
    /** A wider panel, for tables (the preview's stats dashboard). */
    wide?: boolean;
    onclose: () => void;
    children: Snippet<[close: () => void]>;
  }
  let { title, wide = false, onclose, children }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let panel = $state<HTMLDivElement>();
  let closing = $state(false);

  $effect(() => {
    dialog?.showModal();
    // Focus the dialog itself, not the ✕, so no focus ring flashes on open; Tab still reaches every control.
    panel?.focus();
  });

  function close(): void {
    if (closing) return;
    if (prefersReducedMotion()) {
      dialog?.close();
      return;
    }
    closing = true;
    setTimeout(() => dialog?.close(), 180);
  }
</script>

<dialog
  bind:this={dialog}
  class:closing
  class:wide
  aria-labelledby="modal-title"
  {onclose}
  oncancel={(e) => {
    e.preventDefault();
    close();
  }}
  onclick={(e) => {
    if (e.target === dialog) close();
  }}
>
  <div class="panel" bind:this={panel} tabindex="-1">
    <header>
      <h2 id="modal-title">{title}</h2>
      <button type="button" class="x" aria-label="Close" onclick={close}>
        <Icon name="close" />
      </button>
    </header>
    {@render children(close)}
  </div>
</dialog>

<style>
  dialog {
    width: min(480px, calc(100vw - 32px));
    max-height: calc(100dvh - 48px);
    padding: 0;
    border: 0;
    border-radius: 14px;
    background: var(--surface);
    color: var(--ink);
    box-shadow:
      0 0 0 1px var(--surface-edge),
      0 24px 80px rgb(0 0 0 / 0.25);
    animation: dialog-in 0.28s cubic-bezier(0.2, 0.8, 0.2, 1);
  }
  dialog::backdrop {
    background: rgb(0 0 0 / 0.35);
    animation: fade-in 0.28s ease;
  }
  dialog.closing {
    animation: dialog-out 0.18s ease forwards;
  }
  dialog.closing::backdrop {
    animation: fade-out 0.18s ease forwards;
  }
  .panel {
    padding: 22px 24px 26px;
    outline: none;
  }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 18px;
  }
  h2 {
    margin: 0;
    font-family: var(--serif);
    font-size: 1.75rem;
    font-weight: 500;
    letter-spacing: -0.01em;
  }
  .x {
    width: 44px;
    height: 44px;
    margin-right: -10px;
    border: 0;
    border-radius: 10px;
    background: transparent;
    display: grid;
    place-items: center;
  }
  /* Only where a pointer really hovers: on touch screens a hover style sticks after a tap. */
  @media (hover: hover) {
    .x:hover {
      background: var(--soft);
    }
  }
  @keyframes dialog-in {
    from {
      opacity: 0;
      transform: translateY(16px) scale(0.97);
    }
  }
  @keyframes dialog-out {
    to {
      opacity: 0;
      transform: translateY(10px) scale(0.98);
    }
  }
  @keyframes fade-in {
    from {
      opacity: 0;
    }
  }
  @keyframes fade-out {
    to {
      opacity: 0;
    }
  }
  dialog.wide {
    width: min(760px, calc(100vw - 32px));
  }
  @media (max-width: 560px) {
    dialog {
      width: 100vw;
      max-width: 100vw;
      margin: auto 0 0;
      border-radius: 18px 18px 0 0;
      animation-name: sheet-in;
    }
    /* Keep the sheet's last line clear of the iPhone home bar. */
    .panel {
      padding-bottom: max(26px, calc(14px + env(safe-area-inset-bottom)));
    }
    dialog.closing {
      animation-name: sheet-out;
    }
    @keyframes sheet-in {
      from {
        transform: translateY(100%);
      }
    }
    @keyframes sheet-out {
      to {
        transform: translateY(100%);
      }
    }
  }
  @media (prefers-reduced-motion: reduce) {
    dialog,
    dialog::backdrop {
      animation: none;
    }
  }
</style>
