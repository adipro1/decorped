// Vite + Vitest configuration: Svelte plugin, base path, demo-content flag and test settings.
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vitest/config';

export default defineConfig(({ mode }) => {
  // DEMO_CONTENT=1 (or `--mode demo`) lets unverified puzzles into a build and shows the test banner and admin tools.
  const demoContent = process.env.DEMO_CONTENT === '1' || mode === 'demo';
  return {
    plugins: [svelte()],
    // GitHub Pages serves the site at the root of its custom domain, https://decorped.com/
    base: '/',
    define: {
      __DEMO_CONTENT__: JSON.stringify(demoContent),
    },
    test: {
      include: ['tests/**/*.test.ts'],
      environment: 'node',
    },
  };
});
