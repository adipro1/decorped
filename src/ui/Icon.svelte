<script lang="ts">
  // Line icons used by the header and buttons. Decorative: the button around them carries the label.
  interface Props {
    name:
      | 'help'
      | 'stats'
      | 'share'
      | 'close'
      | 'check'
      | 'calendar'
      | 'left'
      | 'right'
      | 'moon'
      | 'sun'
      | 'columns';
    size?: number;
  }
  let { name, size = 22 }: Props = $props();
</script>

<svg
  width={size}
  height={size}
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
  aria-hidden="true"
>
  {#if name === 'help'}
    <circle cx="12" cy="12" r="9.5" />
    <path d="M9.5 9.2a2.6 2.6 0 0 1 5 .8c0 1.8-2.5 2.2-2.5 3.8" />
    <path d="M12 17.2h.01" />
  {:else if name === 'stats'}
    <path d="M5 20V12M12 20V5M19 20v-5" />
  {:else if name === 'share'}
    <path d="M12 3v12M7 8l5-5 5 5M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5" />
  {:else if name === 'calendar'}
    <rect x="3.5" y="5" width="17" height="15.5" rx="2.5" />
    <path d="M3.5 10h17M8 3v4M16 3v4" />
  {:else if name === 'left'}
    <path d="m15 6-6 6 6 6" />
  {:else if name === 'right'}
    <path d="m9 6 6 6-6 6" />
  {:else if name === 'moon'}
    <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />
  {:else if name === 'sun'}
    <circle cx="12" cy="12" r="4" />
    <path
      d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"
    />
  {:else if name === 'columns'}
    <rect x="3.5" y="4.5" width="17" height="15" rx="2.5" />
    <path d="M12 4.5v15" />
  {:else if name === 'close'}
    <path d="M6 6l12 12M18 6 6 18" />
  {:else}
    <path d="m5 12.5 4.5 4.5L19 7.5" />
  {/if}
</svg>
