import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, ClipboardList, Copy, RotateCcw, Sparkles } from 'lucide-react';
import { EMPTY_NOTES, EXAMPLE_NOTES, makeVisitSummary } from '../../features/visitSummary';
import type { VisitNotes } from '../../features/visitSummary';

const FIELDS: { key: keyof VisitNotes; label: string; hint: string; placeholder: string }[] = [
  { key: 'concern', label: 'Main concern', hint: 'What would the fictional person like to discuss?', placeholder: 'For example: A fictional person has a dry cough.' },
  { key: 'timeline', label: 'Timeline and details', hint: 'When did it start? What else would be useful to mention?', placeholder: 'For example: It began three days ago.' },
  { key: 'medicines', label: 'Medicines and other notes', hint: 'List relevant details for the example, if any.', placeholder: 'For example: No regular medicines.' },
  { key: 'questions', label: 'Questions for a clinician', hint: 'What would the fictional person like to ask?', placeholder: 'For example: What should I discuss at my visit?' },
];

export default function VisitSummaryPage() {
  const [notes, setNotes] = useState<VisitNotes>({ ...EMPTY_NOTES });
  const [summary, setSummary] = useState<string | null>(null);
  const [message, setMessage] = useState('');
  const [aiConsent, setAiConsent] = useState(false);
  const [aiSummary, setAiSummary] = useState<string | null>(null);
  const [aiError, setAiError] = useState('');
  const [aiLoading, setAiLoading] = useState(false);

  const [groqConsent, setGroqConsent] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => {
    pending.current?.abort();
    pending.current = null;
  }, []);

  function invalidateRequest() {
    pending.current?.abort();
    pending.current = null;
    setAiLoading(false);
    setGroqConsent(false);
    setAiConsent(false);
    setAiSummary(null);
    setAiError('');
  }

  function update(key: keyof VisitNotes, value: string) {
    invalidateRequest();
    setNotes((current) => ({ ...current, [key]: value }));
    setSummary(null);
    setMessage('');
  }

  function generate(event: FormEvent) {
    event.preventDefault();
    const result = makeVisitSummary(notes);
    setSummary(result);
    setMessage(result ? '' : 'Add at least one note to create a summary.');
  }

  async function explainWithAI() {
    setAiError('');
    setAiSummary(null);
    if (!aiConsent) { setAiError('Choose the consent box before sending fictional notes.'); return; }
    const input = [
      'Main concern: ' + notes.concern,
      'Timeline and details: ' + notes.timeline,
      'Medicines and other notes: ' + notes.medicines,
      'Questions: ' + notes.questions,
    ].join('\n').trim();
    if (input.length > 1200) { setAiError('Shorten the combined fictional notes to 1,200 characters or fewer.'); return; }
    if (!makeVisitSummary(notes)) { setAiError('Add a fictional note first.'); return; }
    if (pending.current) return;
    const request = new AbortController();
    pending.current = request;
    const timeout = window.setTimeout(() => request.abort(), 26000);
    setAiLoading(true);
    setAiConsent(false);
    setGroqConsent(false);
    try {
      const response = await fetch('https://project-ai-gateway.minagayid.workers.dev/v1/chat/completions', {
        method: 'POST', signal: request.signal,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project: 'homzdoctor', consent: true, groqConsent, input }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || payload.error || 'The AI request failed.');
      const text = payload.choices?.[0]?.message?.content;
      if (typeof text !== 'string' || !text.trim()) throw new Error('The model returned an empty response.');
      if (pending.current === request) {
        setAiSummary((payload.provider === 'groq' ? 'Groq' : 'Cloudflare') + ' · ' + text);
      }
    } catch (cause) {
      if (pending.current !== request) return;
      setAiError((cause instanceof Error && !request.signal.aborted ? cause.message : 'AI unavailable.') +
        ' Your local summary is still available.');
      setSummary(makeVisitSummary(notes));
    } finally {
      window.clearTimeout(timeout);
      if (pending.current === request) {
        pending.current = null;
        setAiLoading(false);
      }
    }
  }
  function reset() {
    invalidateRequest();
    setNotes({ ...EMPTY_NOTES });
    setSummary(null);
    setMessage('Notes cleared.');
  }

  async function copy() {
    if (!summary) return;
    try {
      await navigator.clipboard.writeText(summary);
      setMessage('Summary copied to your clipboard.');
    } catch {
      setMessage('Could not copy automatically. Select the summary text to copy it.');
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
          <Link to="/" className="text-lg font-bold tracking-tight text-teal-700">HomzDoctor</Link>
          <Link to="/" className="inline-flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-teal-700"><ArrowLeft className="h-4 w-4" /> Back to home</Link>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-14">
        <div className="max-w-3xl">
          <p className="mb-3 text-sm font-semibold uppercase tracking-wider text-teal-700">Research prototype</p>
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Prepare notes for a visit</h1>
          <p className="mt-4 text-lg leading-7 text-slate-600">Turn a fictional example into an organized set of notes to discuss with a clinician.</p>
        </div>
        <div role="note" className="mt-7 rounded-xl border border-red-200 bg-red-50 p-4 text-sm leading-6 text-red-900">
          <strong>Not for emergencies.</strong> If you or someone else may be having an emergency, such as severe breathing difficulty, severe chest pain, or sudden weakness, call your local emergency number now. This tool does not assess urgency and cannot rule out an emergency.
        </div>
        <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm leading-6 text-amber-950">
          <strong>Use fictional information only.</strong> This is an unaudited research prototype, not medical advice, diagnosis, or triage. Your entries stay in this browser unless you choose the separate AI explanation below. If you opt in, fictional notes go to Cloudflare Workers AI and, only with separate permission if available, to Groq on service failure; this feature does not save them, and you can clear them below.
        </div>
        <div className="mt-8 grid gap-6 lg:grid-cols-2 lg:items-start">
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7" aria-labelledby="notes-heading">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div><h2 id="notes-heading" className="text-xl font-semibold">Your example notes</h2><p className="mt-1 text-sm text-slate-500">Complete any section. No account needed.</p></div>
              <button type="button" onClick={() => { invalidateRequest(); setNotes({ ...EXAMPLE_NOTES }); setSummary(null); setMessage('Fictional example added.'); }} className="inline-flex items-center gap-2 rounded-lg border border-teal-200 px-3 py-2 text-sm font-medium text-teal-700 hover:bg-teal-50"><Sparkles className="h-4 w-4" /> Use fictional example</button>
            </div>
            <form onSubmit={generate} className="mt-6 space-y-5">
              {FIELDS.map((field) => (
                <div key={field.key}>
                  <label htmlFor={field.key} className="block text-sm font-semibold text-slate-800">{field.label}</label>
                  <p id={`${field.key}-hint`} className="mb-2 mt-1 text-xs text-slate-500">{field.hint}</p>
                  <textarea id={field.key} aria-describedby={`${field.key}-hint`} value={notes[field.key]} onChange={(event) => update(field.key, event.target.value)} maxLength={1200} rows={3} placeholder={field.placeholder} className="w-full resize-y rounded-lg border border-slate-300 px-3 py-2 text-sm leading-6 outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100" />
                </div>
              ))}
              <div className="flex flex-wrap gap-3 pt-1">
                <button type="submit" className="rounded-lg bg-teal-700 px-5 py-3 text-sm font-semibold text-white hover:bg-teal-800">Create summary</button>
                <button type="button" onClick={reset} className="inline-flex items-center gap-2 rounded-lg border border-slate-300 px-4 py-3 text-sm font-medium text-slate-700 hover:bg-slate-50"><RotateCcw className="h-4 w-4" /> Clear notes</button>
              </div>
            </form>
            <p role="status" className="mt-4 min-h-5 text-sm text-slate-600">{message}</p>
          </section>
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7" aria-labelledby="summary-heading">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3"><span className="rounded-xl bg-teal-50 p-2.5 text-teal-700"><ClipboardList className="h-5 w-5" /></span><div><h2 id="summary-heading" className="text-xl font-semibold">Visit summary</h2><p className="mt-1 text-sm text-slate-500">A structured copy of your notes</p></div></div>
              {summary && <button type="button" onClick={copy} className="inline-flex items-center gap-2 rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"><Copy className="h-4 w-4" /> Copy</button>}
            </div>
            {summary ? <div className="mt-6 whitespace-pre-wrap rounded-xl bg-slate-50 p-5 text-sm leading-7 text-slate-800" aria-live="polite">{summary}</div> : <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-slate-50 px-6 py-14 text-center"><ClipboardList className="mx-auto h-8 w-8 text-slate-400" /><p className="mt-4 font-medium text-slate-700">Your summary will appear here</p><p className="mt-2 text-sm text-slate-500">Add fictional notes, or use the example, then create a summary.</p></div>}
            <p className="mt-5 text-xs leading-5 text-slate-500">This feature only organizes what you write. It does not interpret symptoms, check medicines, or recommend treatment.</p>
          </section>
          <section className="mt-6 rounded-2xl border border-teal-200 bg-teal-50 p-5 shadow-sm sm:p-7" aria-labelledby="ai-summary-heading">
            <h2 id="ai-summary-heading" className="text-xl font-semibold">Optional Cloudflare AI explanation</h2>
            <p className="mt-2 text-sm leading-6 text-slate-700">This sends only the fictional notes above to the selected model. It can organize wording; it cannot assess urgency, diagnose, or recommend care. Input limit: 1,200 combined characters. Free demo limit: 8 per app per UTC day, 12 across the three apps, and 3 per IP per minute.</p>
            <label className="mt-4 flex items-start gap-2 text-sm leading-6"><input type="checkbox" disabled={aiLoading} checked={aiConsent} onChange={(event) => { setAiConsent(event.target.checked); setGroqConsent(false); }} className="mt-1" /> I agree to send these fictional notes to Cloudflare Workers AI for this request. I will not send real patient or personal health information.</label>
            <label className="mt-3 flex items-start gap-2 text-sm"><input type="checkbox" disabled={!aiConsent || aiLoading} checked={groqConsent} onChange={(event) => setGroqConsent(event.target.checked)} /> Optional: also allow Groq to process the same fictional notes once if Cloudflare inference fails and backup is enabled.</label>
            <button type="button" onClick={explainWithAI} disabled={!aiConsent || aiLoading} className="mt-4 rounded-lg bg-teal-700 px-5 py-3 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-50">{aiLoading ? 'Generating…' : 'Generate an AI-organized note'}</button>
            {aiError && <p className="mt-3 text-sm text-red-700" role="alert">{aiError}</p>}
            {aiSummary && <div className="mt-4 whitespace-pre-wrap rounded-xl border border-teal-200 bg-white p-5 text-sm leading-7 text-slate-800" aria-live="polite"><strong>Model output · organizational draft only</strong>{'\n'}{aiSummary}</div>}
          </section>
        </div>
      </main>
    </div>
  );
}
