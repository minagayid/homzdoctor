/** Organize user-supplied text only; this deliberately performs no triage or inference. */
export interface VisitNotes {
  concern: string;
  timeline: string;
  medicines: string;
  questions: string;
}

export const EMPTY_NOTES: VisitNotes = { concern: '', timeline: '', medicines: '', questions: '' };

export const EXAMPLE_NOTES: VisitNotes = {
  concern: 'A fictional person has a dry cough.',
  timeline: 'It began three days ago and is worse at night.',
  medicines: 'The fictional person takes no regular medicines.',
  questions: 'What should I discuss with a clinician?',
};

export function makeVisitSummary(notes: VisitNotes): string | null {
  const sections: [string, string][] = [
    ['Main concern', notes.concern],
    ['Timeline and details', notes.timeline],
    ['Medicines and other notes', notes.medicines],
    ['Questions for a clinician', notes.questions],
  ];
  const supplied = sections.filter(([, value]) => value.trim().length > 0);
  if (supplied.length === 0) return null;
  return ['VISIT PREPARATION NOTES', 'For discussion only. Not a diagnosis or medical advice.',
    ...supplied.map(([heading, value]) => `${heading}\n${value.trim()}`),
  ].join('\n\n');
}
