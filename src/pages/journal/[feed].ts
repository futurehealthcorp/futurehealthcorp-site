// RSS 2.0 feed of published journal notes, at /journal/rss.xml. No posts, no feed.
import type { APIRoute } from 'astro';
import { getPublishedPosts } from '../../lib/content';
import { SITE } from '../../lib/site';
import { FEED_PATH } from '../../lib/seo';

export async function getStaticPaths() {
  const posts = await getPublishedPosts();
  return posts.length ? [{ params: { feed: 'rss.xml' } }] : [];
}

const esc = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export const GET: APIRoute = async () => {
  const posts = await getPublishedPosts();
  const abs = (p: string) => new URL(p, SITE.url).href;
  const items = posts
    .map((p) => {
      const link = abs(`/journal/${p.id}/`);
      return `    <item>
      <title>${esc(p.data.title)}</title>
      <link>${link}</link>
      <guid isPermaLink="true">${link}</guid>
      <pubDate>${p.data.date.toUTCString()}</pubDate>
      <description>${esc(p.data.summary)}</description>
    </item>`;
    })
    .join('\n');
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>${esc(SITE.name)} Journal</title>
    <link>${abs('/journal/')}</link>
    <atom:link href="${abs(FEED_PATH)}" rel="self" type="application/rss+xml" />
    <description>Notes on connected care from ${esc(SITE.name)}.</description>
    <language>en</language>
${items}
  </channel>
</rss>
`;
  return new Response(xml, { headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' } });
};
