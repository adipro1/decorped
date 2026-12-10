// Vite + Vitest configuration: Svelte plugin, GitHub Pages base path, demo-content flag and test settings.
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vitest/config';

// The GitHub Pages site lives at https://<user>.github.io/decorped/
const REPO_NAME = 'decorped';

export default defineConfig(({ mode }) => {
  // DEMO_CONTENT=1 (or `--mode demo`) lets unverified puzzles into a build and shows the test banner and admin tools.
  const demoContent = process.env.DEMO_CONTENT === '1' || mode === 'demo';
  return {
    plugins: [svelte()],
    base: `/${REPO_NAME}/`,
    define: {
      __DEMO_CONTENT__: JSON.stringify(demoContent),
    },
    test: {
      include: ['tests/**/*.test.ts'],
      environment: 'node',
    },
  };
});
