export const FAQ_GROUPS = ['products', 'data', 'medical', 'working'] as const;
export type FaqGroup = (typeof FAQ_GROUPS)[number];

export const FAQ_GROUP_TITLES: Record<FaqGroup, string> = {
  products: 'Products and availability',
  data: 'Data and privacy',
  medical: 'Medical use',
  working: 'Working with us',
};
