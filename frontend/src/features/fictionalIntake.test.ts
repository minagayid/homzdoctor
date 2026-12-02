import { describe, expect, it } from 'vitest';
import { getIntakeLines, prepareIntakeHandoff } from './fictionalIntake';
import { getClinicianHandoff, reviewDemoHandoff, sendDemoHandoff } from './visitHandoff';

describe.each(['en', 'ar'] as const)('fictional intake review (%s)', (locale) => {
  it('requires an explicit decision for every unassigned line', () => {
    expect(prepareIntakeHandoff(locale, {})).toBeNull();
    expect(prepareIntakeHandoff(locale, { 2: 'timeline', 3: 'questions' })).toBeNull();
    expect(prepareIntakeHandoff(locale, { 2: 'timeline', 3: 'questions', 4: 'unassigned' })).not.toBeNull();
  });

  it('preserves original text, whitespace and row order regardless of the chosen section', () => {
    const lines = getIntakeLines(locale, {});
    const handoff = prepareIntakeHandoff(locale, { 1: 'questions', 2: 'timeline', 3: 'questions', 4: 'unassigned' })!;
    expect(handoff.summary).toBe(lines.map(({ text }) => text).join('\n'));
    expect(handoff.summary).toContain(lines[1].text);
    expect(lines[1].text).not.toBe(lines[1].text.trim());
    expect(handoff.lines[0]).toMatchObject({ number: 1, section: 'concern', decision: undefined });
    expect(handoff.lines[3]).toMatchObject({ number: 4, section: 'unassigned', decision: 'unassigned' });
  });

  it('shows the completed handoff only to the assigned simulated clinician', () => {
    const draft = prepareIntakeHandoff(locale, { 2: 'timeline', 3: 'questions', 4: 'unassigned' })!;
    expect(getClinicianHandoff(draft, 'assigned')).toBeNull();
    const sent = sendDemoHandoff(draft);
    expect(getClinicianHandoff(sent, 'other')).toBeNull();
    expect(reviewDemoHandoff(sent, 'other')).toBe(sent);
    expect(getClinicianHandoff(sent, 'assigned')?.summary).toBe(draft.summary);
    const reviewed = reviewDemoHandoff(sent, 'assigned');
    expect(reviewed.reviewed).toBe(true);
    expect(getClinicianHandoff(reviewed, 'other')).toBeNull();
  });
});
