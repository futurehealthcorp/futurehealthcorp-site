// Pages must read content only through these helpers, so drafts never leak.
import { getCollection } from 'astro:content';

export async function getProducts() {
  const all = await getCollection('products');
  return all.sort((a, b) => a.data.order - b.data.order || a.data.name.localeCompare(b.data.name, 'en'));
}

export async function getPublishedPosts() {
  const all = await getCollection('journal', (e) => !e.data.draft);
  return all.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf() || a.id.localeCompare(b.id, 'en'));
}
