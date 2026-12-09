// Entry point: loads styles, waits briefly for the web fonts so text doesn't jump, then mounts the Svelte app in #app.
import { mount } from 'svelte';
import './style.css';
import App from './ui/App.svelte';

/** The faces the first screen uses; the rest load on demand. */
const FIRST_FACES = ['500 1em Newsreader', '400 1em "Libre Franklin"', '700 1em "Libre Franklin"'];
/** On a slow connection, show the page in fallback fonts rather than keep it blank for longer. */
const MAX_WAIT_MS = 1000;

async function fontsOrTimeout(): Promise<void> {
  if (!('fonts' in document)) return;
  const loads = Promise.all(FIRST_FACES.map((face) => document.fonts.load(face))).catch(() => []);
  await Promise.race([loads, new Promise((resolve) => setTimeout(resolve, MAX_WAIT_MS))]);
}

// iOS Safari applies :active (the press-in on buttons and tiles) only on pages that listen for touches.
document.addEventListener('touchstart', () => {}, { passive: true });

const target = document.querySelector<HTMLElement>('#app');
if (target) {
  void fontsOrTimeout().then(() => {
    mount(App, { target });
    target.classList.add('ready');
  });
}
