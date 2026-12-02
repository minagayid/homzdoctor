import { describe, expect, it } from 'vitest';
import { addDemoRequest, getClinicianHandoff, reviewDemoHandoff, sendDemoHandoff, startDemoHandoff } from './visitHandoff';

describe('fictional visit handoff', () => {
  it('keeps notes verbatim and waits for an explicit mock handoff', () => {
    expect(startDemoHandoff(' ')).toBeNull();
    const draft = startDemoHandoff('Concern\nنص وهمي')!;
    expect(draft.summary).toBe('Concern\nنص وهمي');
    expect(getClinicianHandoff(draft, 'assigned')).toBeNull();
    expect(getClinicianHandoff(sendDemoHandoff(draft), 'assigned')?.summary).toBe(draft.summary);
  });

  it('only shows the case to its assigned mock clinician', () => {
    const sent = sendDemoHandoff(startDemoHandoff('Fictional summary')!);
    expect(getClinicianHandoff(sent, 'other')).toBeNull();
    expect(reviewDemoHandoff(sent, 'other')).toBe(sent);
    expect(getClinicianHandoff(reviewDemoHandoff(sent, 'assigned'), 'other')).toBeNull();
  });

  it('requires an assigned mock review and does not duplicate a simulated request', () => {
    const sent = sendDemoHandoff(startDemoHandoff('Fictional summary')!);
    expect(addDemoRequest(sent, 'assigned', 'follow-up')).toBe(sent);
    const reviewed = reviewDemoHandoff(sent, 'assigned');
    expect(addDemoRequest(reviewed, 'other', 'follow-up')).toBe(reviewed);
    const requested = addDemoRequest(reviewed, 'assigned', 'follow-up');
    expect(requested.requests).toEqual(['follow-up']);
    expect(addDemoRequest(requested, 'assigned', 'follow-up')).toBe(requested);
  });
});
