// Vite + Vitest configuration: Svelte plugin, base path, demo-content flag and test settings.
import { svelte } from '@sveltejs/vite-plugin-svelte';
import type { Plugin } from 'vite';
import { defineConfig } from 'vitest/config';
import { releasedPuzzles } from './src/game/release';
import type { Puzzle } from './src/shared/types';

/** The preview (decorped.com/preview/): hidden from search engines, and the early theme script reads the preview's own key. */
function previewHtml(): Plugin {
  return {
    name: 'preview-html',
    transformIndexHtml: (html) =>
      html
        .replace('<head>', '<head>\n    <meta name="robots" content="noindex, nofollow" />')
        .replace("'decorped:theme'", "'decorped-preview:theme'"),
  };
}

/**
 * Public builds: content/puzzles.json is cut to the released puzzles before it is bundled, so puzzles
 * that aren't verified yet (and their answers) never reach the public site's code.
 */
function releasedOnly(): Plugin {
  return {
    name: 'released-only',
    enforce: 'pre',
    apply: 'build',
    transform(code, id) {
      if (!id.replace(/\\/g, '/').endsWith('/content/puzzles.json')) return null;
      return { code: JSON.stringify(releasedPuzzles(JSON.parse(code) as Puzzle[])), map: null };
    },
  };
}

export default defineConfig(({ mode }) => {
  // `--mode preview` builds https://decorped.com/preview/: every puzzle, test banner and admin tools.
  const preview = mode === 'preview';
  // DEMO_CONTENT=1 (or `--mode demo`) lets unverified puzzles into a build and shows the test banner and admin tools.
  const demoContent = process.env.DEMO_CONTENT === '1' || mode === 'demo' || preview;
  return {
    plugins: [
      svelte(),
      ...(preview ? [previewHtml()] : []),
      ...(demoContent ? [] : [releasedOnly()]),
    ],
    // GitHub Pages serves the site at the root of its custom domain, https://decorped.com/
    base: preview ? '/preview/' : '/',
    define: {
      __DEMO_CONTENT__: JSON.stringify(demoContent),
      __PREVIEW__: JSON.stringify(preview),
    },
    test: {
      include: ['tests/**/*.test.ts'],
      environment: 'node',
    },
  };
});
