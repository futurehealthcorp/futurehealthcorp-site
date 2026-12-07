export const STAGES = ['in-development', 'pilot', 'available'] as const;
export type Stage = (typeof STAGES)[number];

export const STAGE_LABEL: Record<Stage, string> = {
  'in-development': 'In development',
  pilot: 'In pilot',
  available: 'Available',
};
