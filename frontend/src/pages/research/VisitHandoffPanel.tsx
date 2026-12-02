import { useState } from 'react';
import {
  addDemoRequest, getClinicianHandoff, MOCK_HISTORY, MOCK_REQUESTS,
  reviewDemoHandoff, sendDemoHandoff, startDemoHandoff,
} from '../../features/visitHandoff';
import type { DemoClinician, DemoHandoff } from '../../features/visitHandoff';

const actionStyle = 'rounded-lg border border-teal-200 px-3 py-2 text-sm font-medium text-teal-800 hover:bg-teal-50 disabled:opacity-50';

export default function VisitHandoffPanel({ summary, arabic }: { summary: string; arabic: boolean }) {
  const [handoff, setHandoff] = useState<DemoHandoff | null>(null);
  const [clinician, setClinician] = useState<DemoClinician>('assigned');
  const clinicianView = handoff ? getClinicianHandoff(handoff, clinician) : null;

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7 lg:col-span-2" aria-labelledby="handoff-heading">
      <h2 id="handoff-heading" className="text-xl font-semibold">Fictional clinician handoff</h2>
      <p className="mt-2 text-sm leading-6 text-slate-600">An in-browser simulation. Use the included example history to follow what the fictional patient and assigned clinician can see.</p>
      <details className="mt-4 rounded-lg border border-slate-200 px-4 py-3">
        <summary className="cursor-pointer font-medium">Example visit history</summary>
        <ol className="mt-3 space-y-2 text-sm text-slate-600">
          {MOCK_HISTORY.map((entry) => (
            <li key={entry.date}><time className="font-mono text-xs" dateTime={entry.date}>{entry.date}</time>{' · '}
              {arabic ? <span lang="ar" dir="rtl">{entry.arabic}</span> : entry.title}
            </li>
          ))}
        </ol>
      </details>
      {!handoff && (
        <button type="button" className={`mt-4 ${actionStyle}`} onClick={() => setHandoff(startDemoHandoff(summary))}>Prepare mock handoff</button>
      )}
      {handoff && !handoff.sent && (
        <div className="mt-4">
          <p className="text-sm text-slate-600" role="status">Fictional summary ready for the assigned mock clinician.</p>
          <button type="button" className={`mt-2 ${actionStyle}`} onClick={() => setHandoff(sendDemoHandoff(handoff))}>Simulate sending to clinician</button>
        </div>
      )}
      {handoff?.sent && (
        <div className="mt-4 space-y-3">
          <p className="text-sm text-slate-600" role="status">{handoff.reviewed ? 'Mock review recorded.' : 'Waiting for fictional review.'}</p>
          <label htmlFor="demo-review-role" className="block text-sm font-medium">Preview a mock role</label>
          <select id="demo-review-role" value={clinician} onChange={(event) => setClinician(event.target.value === 'other' ? 'other' : 'assigned')} className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
            <option value="assigned">Assigned mock clinician</option>
            <option value="other">Other mock clinician</option>
          </select>
          {clinicianView ? (
            <>
              <div dir="auto" className="whitespace-pre-wrap rounded-lg bg-slate-50 p-4 text-sm text-slate-700">{clinicianView.summary}</div>
              {!clinicianView.reviewed ? (
                <button className={actionStyle} type="button" onClick={() => setHandoff(reviewDemoHandoff(handoff, clinician))}>Record mock review</button>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {MOCK_REQUESTS.map((request) => (
                    <button type="button" key={request.id} className={actionStyle} disabled={clinicianView.requests.includes(request.id)}
                      onClick={() => setHandoff(addDemoRequest(handoff, clinician, request.id))}>{request.label}</button>
                  ))}
                </div>
              )}
              {clinicianView.requests.length > 0 && (
                <ul className="list-inside list-disc text-sm text-slate-600" aria-label="Simulated requests" aria-live="polite">
                  {MOCK_REQUESTS.filter((request) => clinicianView.requests.includes(request.id)).map((request) => (
                    <li key={request.id}>{request.label.replace('Simulate ', 'Simulated ')}</li>
                  ))}
                </ul>
              )}
            </>
          ) : <p role="status" className="text-sm font-medium text-slate-600">This mock clinician has no assigned case.</p>}
        </div>
      )}
    </section>
  );
}
