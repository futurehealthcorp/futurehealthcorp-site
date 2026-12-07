// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import redirects from './redirects.json' with { type: 'json' };

const SITE = 'https://futurehealthcorp.com';
const redirectPaths = Object.keys(redirects).map((p) => `${SITE}${p}/`);

export default defineConfig({
  site: SITE,
  trailingSlash: 'always',
  build: { format: 'directory' },
  redirects,
  integrations: [
    // Guard: redirect stubs must never enter the sitemap, so filter them out explicitly.
    sitemap({ filter: (page) => !redirectPaths.includes(page) }),
  ],
});
