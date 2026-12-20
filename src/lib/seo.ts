// Structured data (JSON-LD) for search engines. Deliberately minimal: no address,
// no legal entity, no people. check_seo.py enforces that and keeps it in sync with the page.
import { SITE } from './site';

const abs = (path: string) => new URL(path, SITE.url).href;

export const organization = {
  '@type': 'Organization',
  '@id': abs('/#organization'),
  name: SITE.name,
  url: abs('/'),
  logo: abs('/apple-touch-icon.png'),
  email: SITE.email,
  description: SITE.description,
};

export function homeLd() {
  return [
    { '@context': 'https://schema.org', ...organization },
    { '@context': 'https://schema.org', '@type': 'WebSite', name: SITE.name, url: abs('/'), publisher: { '@id': organization['@id'] } },
  ];
}

/** Plain text from a short markdown answer: links keep their text, emphasis marks go. */
export function markdownToText(md: string) {
  return md
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/(\*\*|__|\*|_|`)/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

export function faqPageLd(items: { question: string; answer: string }[]) {
  return {
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: items.map((i) => ({
      '@type': 'Question',
      name: i.question,
      acceptedAnswer: { '@type': 'Answer', text: markdownToText(i.answer) },
    })),
  };
}

export function articleLd(a: { title: string; summary: string; date: Date; path: string; image: string }) {
  return {
    '@context': 'https://schema.org',
    '@type': 'BlogPosting',
    headline: a.title,
    description: a.summary,
    datePublished: a.date.toISOString().slice(0, 10),
    url: abs(a.path),
    mainEntityOfPage: abs(a.path),
    image: abs(a.image),
    author: { '@id': organization['@id'], '@type': 'Organization', name: SITE.name },
    publisher: { ...organization },
  };
}

/** JSON for a <script type="application/ld+json">; "<" is escaped so text can never close the tag. */
export function ldScript(data: unknown) {
  return JSON.stringify(data).replace(/</g, '\\u003c');
}

export const ogImageFor = (postId: string) => `/og/journal/${postId}.jpg`;
export const FEED_PATH = '/journal/rss.xml';
