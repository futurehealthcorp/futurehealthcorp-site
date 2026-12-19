import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';
import { STAGES } from './lib/stages';
import { IMAGE_NOTES } from './lib/imageNotes';
import { FAQ_GROUPS } from './lib/faq';
import { FIGURE_IDS } from './lib/figures';

const products = defineCollection({
  loader: glob({ base: './src/content/products', pattern: '*.md' }),
  schema: ({ image }) =>
    z.strictObject({
      name: z.string().min(1),
      tagline: z.string().min(1).max(120),
      stage: z.enum(STAGES),
      order: z.number().int(),
      audience: z.string().min(1),
      image: image().optional(),
      imageAlt: z.string().min(1).optional(),
      imageNote: z.enum(IMAGE_NOTES).optional(),
    }).refine((d) => !d.image || (d.imageAlt && d.imageNote), {
      message: 'image needs imageAlt and imageNote',
      path: ['image'],
    }),
});

const journal = defineCollection({
  loader: glob({ base: './src/content/journal', pattern: '*.md' }),
  schema: z.strictObject({
    title: z.string().min(1),
    date: z.coerce.date(),
    summary: z.string().min(1),
    draft: z.boolean().default(false),
    products: z.array(z.string().min(1)).default([]),
    figure: z.enum(FIGURE_IDS).optional(),
  }),
});

const faq = defineCollection({
  loader: glob({ base: './src/content/faq', pattern: '*.md' }),
  schema: z.strictObject({
    question: z.string().min(1).max(140),
    group: z.enum(FAQ_GROUPS),
    products: z.array(z.string().min(1)).default([]),
    order: z.number().int(),
  }),
});

export const collections = { products, journal, faq };
