// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import redirects from './redirects.json' with { type: 'json' };

const redirectPaths = Object.keys(redirects).map((p) => `https://futurehealthcorp.com${p}/`);

export default defineConfig({
  site: 'https://futurehealthcorp.com',
  trailingSlash: 'always',
  build: { format: 'directory' },
  redirects,
  integrations: [
    // Redirect stubs must not be listed as real pages.
    sitemap({ filter: (page) => !redirectPaths.includes(page) }),
  ],
});
