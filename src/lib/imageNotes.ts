export const IMAGE_NOTES = ['design-render', 'illustrative'] as const;
export type ImageNote = (typeof IMAGE_NOTES)[number];
export const IMAGE_NOTE_LABEL: Record<ImageNote, string> = {
  'design-render': 'Design render',
  illustrative: 'Illustrative image',
};
