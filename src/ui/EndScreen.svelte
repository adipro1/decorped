<script lang="ts">
  // End screen: full quote, company, date, source link, what it actually meant, and the share button.
  import type { Company, GameResult, Puzzle } from '../shared/types';
  import { shareText } from '../share/shareText';

  interface Props {
    puzzle: Puzzle;
    answer: Company;
    result: GameResult;
    onstats: () => void;
  }
  let { puzzle, answer, result, onstats }: Props = $props();

  const text = $derived(shareText(result, location.origin + import.meta.env.BASE_URL));
  let status = $state('');

  async function share(): Promise<void> {
    try {
      await navigator.clipboard.writeText(text);
      status = 'Copied!';
    } catch {
      status = 'Copy the text below.';
    }
  }
</script>

<section class="end">
  <h2>{result.companySolved ? 'You got it!' : 'Out of guesses'}</h2>
  <blockquote>“{puzzle.quote}”</blockquote>
  <p><strong>{answer.name}</strong> · {puzzle.date}</p>
  <p><strong>What it actually meant:</strong> {puzzle.meaningExplained}</p>
  <p>
    <a href={puzzle.sourceUrl} target="_blank" rel="noopener noreferrer">{puzzle.sourceTitle}</a>
  </p>
  <pre class="share-text">{text}</pre>
  <div class="row">
    <button type="button" onclick={share}>Share</button>
    <button type="button" onclick={onstats}>Stats</button>
    <span class="status" role="status">{status}</span>
  </div>
</section>
