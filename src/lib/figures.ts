// Diagrams shown under a journal note's lede. Text only: no numbers, no data.
// `label` is read by screen readers in place of the drawing; `caption` is shown under it.
export interface Box { title: string; sub?: string; emphasis?: boolean }
export interface FlowFigureData { kind: 'flow'; label: string; caption: string; columns: Box[][] }
export interface SpectrumFigureData { kind: 'spectrum'; label: string; caption: string; left: Box; middle: Box; right: Box }
export type FigureData = FlowFigureData | SpectrumFigureData;

export const FIGURES = {
  'signal-quality': {
    kind: 'flow',
    label: 'Diagram: a sensor reading travels with a measure of its own quality, through the model, to an output that marks what is uncertain.',
    caption: 'Every reading carries a measure of its own quality, so the output can say where it is unsure.',
    columns: [
      [{ title: 'Sensor', sub: 'placed for the room it works in' }],
      [{ title: 'Reading', sub: 'with a measure of its own quality' }],
      [{ title: 'Model' }],
      [{ title: 'Output', sub: 'marks what is uncertain', emphasis: true }],
    ],
  },
  'alert-balance': {
    kind: 'spectrum',
    label: 'Diagram: a scale from too many alerts, where people stop responding, to too few alerts, where problems go unnoticed. The balance in the middle is set by the care team.',
    caption: 'There is no single correct threshold. Each facility sets the balance for its residents and staffing.',
    left: { title: 'Too many alerts', sub: 'people stop responding' },
    middle: { title: 'Set by the care team', sub: 'adjusted as the team learns', emphasis: true },
    right: { title: 'Too few alerts', sub: 'problems go unnoticed' },
  },
  'draft-review': {
    kind: 'flow',
    label: 'Diagram: the visit becomes a draft marked as unapproved; it enters the record only after the clinician reviews and approves it.',
    caption: 'The software drafts. The clinician decides what enters the record.',
    columns: [
      [{ title: 'Visit', sub: 'clinician and patient talk as usual' }],
      [{ title: 'Draft', sub: 'clearly marked as unapproved' }],
      [{ title: 'Clinician review', sub: 'edit, then approve', emphasis: true }],
      [{ title: 'Record', sub: 'only after approval' }],
    ],
  },
  'two-devices': {
    kind: 'flow',
    label: 'Diagram: the watch follows the day and the ring follows the night; software combines both into one plain suggestion, such as ease the pace.',
    caption: 'Neither device sees the whole picture alone. Together they are designed to produce one suggestion at a time.',
    columns: [
      [{ title: 'Watch', sub: 'the day: heart rate, effort, time on the move' }, { title: 'Ring', sub: 'the night: sleep, resting heart rate' }],
      [{ title: 'Software', sub: 'combines both' }],
      [{ title: '\u201cEase the pace.\u201d', sub: 'one suggestion, with its reasons', emphasis: true }],
    ],
  },
} as const satisfies Record<string, FigureData>;

export type FigureId = keyof typeof FIGURES;
export const FIGURE_IDS = Object.keys(FIGURES) as [FigureId, ...FigureId[]];
