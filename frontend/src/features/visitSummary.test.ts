import { describe, expect, it } from 'vitest';
import { EMPTY_NOTES, EXAMPLE_NOTES, makeVisitSummary } from './visitSummary';

describe('visit preparation notes', () => {
  it('does not produce a summary for empty or whitespace-only input', () => {
    expect(makeVisitSummary(EMPTY_NOTES)).toBeNull();
    expect(makeVisitSummary({ ...EMPTY_NOTES, concern: ' \n ' })).toBeNull();
  });

  it('organizes only supplied fictional text without adding findings', () => {
    expect(makeVisitSummary(EXAMPLE_NOTES)).toBe([
      'VISIT PREPARATION NOTES',
      'For discussion only. Not a diagnosis or medical advice.',
      'Main concern\nA fictional person has a dry cough.',
      'Timeline and details\nIt began three days ago and is worse at night.',
      'Medicines and other notes\nThe fictional person takes no regular medicines.',
      'Questions for a clinician\nWhat should I discuss with a clinician?',
    ].join('\n\n'));
  });

  it('preserves line breaks and excludes unfilled sections', () => {
    const result = makeVisitSummary({ ...EMPTY_NOTES, questions: '  First question?\nSecond question?  ' });
    expect(result).toContain('Questions for a clinician\nFirst question?\nSecond question?');
    expect(result).not.toContain('Main concern');
    expect(result).not.toContain('medicines');
  });
});
