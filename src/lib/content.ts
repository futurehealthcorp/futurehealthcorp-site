// Pages must read content only through these helpers, so drafts never leak.
import { getCollection } from 'astro:content';
import { FAQ_GROUPS } from './faq';

export async function getProducts() {
  const all = await getCollection('products');
  return all.sort((a, b) => a.data.order - b.data.order || a.data.name.localeCompare(b.data.name, 'en'));
}

export async function getPublishedPosts() {
  const all = await getCollection('journal', (e) => !e.data.draft);
  return all.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf() || a.id.localeCompare(b.id, 'en'));
}

/** All FAQ entries, or only those that name productId. Unknown product ids fail the build. */
export async function getFaqs(productId?: string) {
  const [all, products] = await Promise.all([getCollection('faq'), getCollection('products')]);
  const ids = new Set(products.map((p) => p.id));
  for (const f of all) {
    if (!f.body?.trim()) throw new Error(`FAQ "${f.id}" has no answer`);
    for (const p of f.data.products) {
      if (!ids.has(p)) throw new Error(`FAQ "${f.id}" names unknown product "${p}"`);
    }
  }
  const list = productId ? all.filter((f) => f.data.products.includes(productId)) : all;
  return list.sort(
    (a, b) =>
      FAQ_GROUPS.indexOf(a.data.group) - FAQ_GROUPS.indexOf(b.data.group) ||
      a.data.order - b.data.order ||
      a.id.localeCompare(b.id, 'en'),
  );
}
