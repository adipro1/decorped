<script lang="ts">
  // How to play: three steps, shown automatically on the first visit and from the ? button.
  import Modal from './Modal.svelte';

  interface Props {
    onclose: () => void;
  }
  let { onclose }: Props = $props();
</script>

<Modal title="How to play" {onclose}>
  {#snippet children(close)}
    <p class="lead">
      Companies rarely say what they mean. Every day, decode one real sentence from a company
      announcement.
    </p>
    <ol class="how">
      <li><b>Read the quote.</b> It's copied word for word from a real announcement.</li>
      <li><b>Pick what it really means.</b> Four options, one try.</li>
      <li>
        <b>Guess the company.</b> Six tries. After each miss you see how close you were, and a longer
        piece of the announcement.
      </li>
    </ol>
    <div class="example" aria-hidden="true">
      <span class="tile miss"><b>Japan</b><small>no match</small></span>
      <span class="tile dir"><b>1985</b><small>later ↑</small></span>
      <span class="tile match"><b>Tech</b><small>match</small></span>
    </div>
    <p class="key">
      Grey: not the same as the answer. Yellow: the answer is in that direction, here founded after
      1985. Green: same as the answer.
    </p>
    <button type="button" class="play" onclick={close}>Play</button>
  {/snippet}
</Modal>

<style>
  .lead {
    margin: 0 0 18px;
    font-size: 1.0625rem;
    line-height: 1.5;
  }
  .how {
    margin: 0;
    padding-left: 1.25rem;
    display: grid;
    gap: 10px;
    line-height: 1.45;
  }
  .example {
    margin-top: 20px;
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6px;
  }
  .tile {
    min-height: 52px;
    border-radius: 6px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    line-height: 1.15;
  }
  .tile b {
    font-size: 0.9375rem;
  }
  .tile small {
    font-size: 0.78rem;
    font-weight: 600;
  }
  .miss {
    background: var(--miss);
    color: var(--miss-ink);
  }
  .dir {
    background: var(--dir);
    color: var(--match-ink);
  }
  .match {
    background: var(--match);
    color: var(--match-ink);
  }
  .key {
    margin: 10px 0 0;
    font-size: 0.875rem;
    line-height: 1.5;
    color: var(--muted);
  }
  .play {
    width: 100%;
    height: 52px;
    margin-top: 22px;
    border: 0;
    border-radius: 999px;
    background: var(--ink);
    color: var(--bg);
    font-size: 1.0625rem;
    font-weight: 700;
    transition: transform 0.12s ease;
  }
  .play:active {
    transform: scale(0.98);
  }
</style>
