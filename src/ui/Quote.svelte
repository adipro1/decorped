<script lang="ts">
  // The day's corporate quote, large in round 1 and smaller once the player moves on.
  import { startsMidSentence } from './format';
  interface Props {
    text: string;
    size?: 'large' | 'small';
  }
  let { text, size = 'large' }: Props = $props();
  // A quote cut from the middle of a sentence gets a leading ellipsis; the quote text itself is unchanged.
  const lead = $derived(startsMidSentence(text) ? '…' : '');
</script>

<blockquote class={size}>“{lead}{text}”</blockquote>

<style>
  blockquote {
    margin: 0;
    font-family: var(--serif);
    font-weight: 400;
    letter-spacing: -0.01em;
    text-wrap: pretty;
  }
  .large {
    font-size: clamp(1.625rem, 1.1rem + 2vw, 2.375rem);
    line-height: 1.26;
  }
  .small {
    font-size: clamp(1.25rem, 1.05rem + 0.8vw, 1.5rem);
    line-height: 1.34;
    color: var(--ink-soft);
  }
</style>
