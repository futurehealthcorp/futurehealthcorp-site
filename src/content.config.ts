import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';
import { STAGES } from './lib/stages';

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
    }),
});

const journal = defineCollection({
  loader: glob({ base: './src/content/journal', pattern: '*.md' }),
  schema: z.strictObject({
    title: z.string().min(1),
    date: z.coerce.date(),
    summary: z.string().min(1),
    draft: z.boolean().default(false),
  }),
});

export const collections = { products, journal };
