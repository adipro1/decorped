<script lang="ts">
  // Before launch day: when puzzle #1 goes live, a live countdown, and a way into How to play.
  import { countOf, formatCountdown, launchDayLabel, msUntilLaunch } from './format';
  import { rise } from './motion';

  interface Props {
    onhelp: () => void;
    /** Called once, when the countdown reaches launch. */
    onlaunch: () => void;
  }
  let { onhelp, onlaunch }: Props = $props();

  const DAY = 24 * 60 * 60 * 1000;
  let left = $state(msUntilLaunch(new Date()));

  $effect(() => {
    const timer = setInterval(() => {
      left = msUntilLaunch(new Date());
      if (left <= 0) {
        clearInterval(timer);
        onlaunch();
      }
    }, 1000);
    return () => clearInterval(timer);
  });

  const days = $derived(Math.floor(Math.max(0, left) / DAY));
  const clock = $derived(formatCountdown(Math.max(0, left) % DAY));
</script>

<section class="wait">
  <p class="kick" in:rise>Puzzle #1</p>
  <h2 in:rise={{ delay: 80 }}>Goes live on {launchDayLabel()}</h2>
  <p class="count" role="timer" aria-label="Time until puzzle #1" in:rise={{ delay: 160 }}>
    {#if days > 0}<span class="days">{countOf(days, 'day')}</span>{/if}
    <b>{clock}</b>
  </p>
  <p class="lead" in:rise={{ delay: 240 }}>
    One real sentence from a company announcement every day. Work out what it really means, then
    guess who said it.
  </p>
  <button type="button" class="secondary" onclick={onhelp} in:rise={{ delay: 320 }}>
    How to play
  </button>
</section>

<style>
  .wait {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding-top: var(--space-4);
  }
  .kick {
    margin: 0;
    font-weight: 600;
    color: var(--muted);
  }
  h2 {
    margin: 10px 0 0;
    font-family: var(--serif);
    font-weight: 500;
    font-size: clamp(2.25rem, 1.5rem + 3.5vw, 3.25rem);
    line-height: 1.05;
    letter-spacing: -0.025em;
    text-wrap: balance;
  }
  .count {
    margin: var(--space-5) 0 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 2px;
  }
  .count b {
    font-size: clamp(3rem, 2rem + 5vw, 4.5rem);
    font-weight: 800;
    line-height: 1;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
  }
  .days {
    font-weight: 700;
    color: var(--muted);
  }
  .lead {
    max-width: 34ch;
    margin: var(--space-5) 0 0;
    color: var(--muted);
    font-size: 1.0625rem;
    line-height: 1.5;
  }
  .secondary {
    margin-top: var(--space-5);
    height: 54px;
    padding: 0 30px;
    border: 2px solid var(--line-strong);
    border-radius: 999px;
    background: var(--bg);
    font-size: 1.0625rem;
    font-weight: 700;
    transition:
      transform 0.12s ease,
      border-color 0.2s ease;
  }
  /* Only where a pointer really hovers: on touch screens a hover style sticks after a tap. */
  @media (hover: hover) {
    .secondary:hover {
      border-color: var(--ink);
    }
  }
  .secondary:active {
    transform: scale(0.97);
  }
</style>
