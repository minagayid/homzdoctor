import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, ClipboardList, Copy, RotateCcw, Sparkles } from 'lucide-react';
import { EMPTY_NOTES, EXAMPLE_NOTES, makeVisitSummary } from '../../features/visitSummary';
import { ARABIC_EXAMPLE_NOTES } from '../../features/visitHandoff';
import VisitHandoffPanel from './VisitHandoffPanel';
import { PATHS } from '../../routes/paths';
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
  const [arabicExample, setArabicExample] = useState(false);
  const [message, setMessage] = useState('');
  const [aiConsent, setAiConsent] = useState(false);
  const [aiSummary, setAiSummary] = useState<string | null>(null);
  const [aiError, setAiError] = useState('');
  const [aiLoading, setAiLoading] = useState(false);

  function update(key: keyof VisitNotes, value: string) {
    setNotes((current) => ({ ...current, [key]: value }));
    setSummary(null);
    setAiSummary(null);
    setAiError('');
    setAiConsent(false);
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
    if (!input.replace(/\s/g, '').length) { setAiError('Add a fictional note first.'); return; }
    setAiLoading(true);
    try {
      const response = await fetch('https://project-ai-gateway.minagayid.workers.dev/v1/chat/completions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ project: 'homzdoctor', consent: true, input }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || payload.error || 'The AI request failed.');
      const text = payload.choices?.[0]?.message?.content;
      if (typeof text !== 'string' || !text.trim()) throw new Error('The model returned an empty response.');
      setAiSummary(text);
    } catch (cause) {
      setAiError(cause instanceof Error ? cause.message : 'Could not reach the AI gateway.');
    } finally { setAiLoading(false); }
  }
  function loadExample(arabic: boolean) {
    setNotes({ ...(arabic ? ARABIC_EXAMPLE_NOTES : EXAMPLE_NOTES) });
    setArabicExample(arabic);
    setSummary(null);
    setAiSummary(null);
    setAiError('');
    setAiConsent(false);
    setMessage('Fictional example added.');
  }

  function reset() {
    setNotes({ ...EMPTY_NOTES });
    setArabicExample(false);
    setSummary(null);
    setAiSummary(null);
    setAiError('');
    setAiConsent(false);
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
          {__FICTIONAL_INTAKE_ENABLED__ && (
            <Link className="mt-3 inline-block font-medium text-teal-700 underline" to={PATHS.fictionalIntake}>Review fictional intake lines</Link>
          )}
        </div>
        <div role="note" className="mt-7 rounded-xl border border-red-200 bg-red-50 p-4 text-sm leading-6 text-red-900">
          <strong>Not for emergencies.</strong> If you or someone else may be having an emergency, such as severe breathing difficulty, severe chest pain, or sudden weakness, call your local emergency number now. This tool does not assess urgency and cannot rule out an emergency.
        </div>
        <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm leading-6 text-amber-950">
          <strong>Use fictional information only.</strong> This is an unaudited research prototype, not medical advice, diagnosis, or triage. Your entries stay in this browser unless you choose the separate AI explanation below. If you opt in, only fictional notes are sent to Cloudflare Workers AI for that request; this feature does not save them, and you can clear them below.
        </div>
        <div className="mt-8 grid gap-6 lg:grid-cols-2 lg:items-start">
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7" aria-labelledby="notes-heading">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div><h2 id="notes-heading" className="text-xl font-semibold">Your example notes</h2><p className="mt-1 text-sm text-slate-500">Complete any section. No account needed.</p></div>
              <div className="flex flex-wrap gap-2"><button type="button" onClick={() => loadExample(false)} className="inline-flex items-center gap-2 rounded-lg border border-teal-200 px-3 py-2 text-sm font-medium text-teal-700 hover:bg-teal-50"><Sparkles className="h-4 w-4" /> Use fictional example</button>
              <button type="button" lang="ar" dir="rtl" onClick={() => loadExample(true)} className="rounded-lg border border-teal-200 px-3 py-2 text-sm font-medium text-teal-700 hover:bg-teal-50">مثال وهمي بالعربي</button></div>
            </div>
            <form onSubmit={generate} className="mt-6 space-y-5">
              {FIELDS.map((field) => (
                <div key={field.key}>
                  <label htmlFor={field.key} className="block text-sm font-semibold text-slate-800">{field.label}</label>
                  <p id={`${field.key}-hint`} className="mb-2 mt-1 text-xs text-slate-500">{field.hint}</p>
                  <textarea dir="auto" id={field.key} aria-describedby={`${field.key}-hint`} value={notes[field.key]} onChange={(event) => update(field.key, event.target.value)} maxLength={1200} rows={3} placeholder={field.placeholder} className="w-full resize-y rounded-lg border border-slate-300 px-3 py-2 text-sm leading-6 outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100" />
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
          {summary && <VisitHandoffPanel summary={summary} arabic={arabicExample} />}
          <section className="mt-6 rounded-2xl border border-teal-200 bg-teal-50 p-5 shadow-sm sm:p-7" aria-labelledby="ai-summary-heading">
            <h2 id="ai-summary-heading" className="text-xl font-semibold">Optional Cloudflare AI explanation</h2>
            <p className="mt-2 text-sm leading-6 text-slate-700">This sends only the fictional notes above to the selected model. It can organize wording; it cannot assess urgency, diagnose, or recommend care. Input limit: 1,200 combined characters. Free demo limit: 8 per app per UTC day, 12 across the three apps, and 3 per IP per minute.</p>
            <label className="mt-4 flex items-start gap-2 text-sm leading-6"><input type="checkbox" checked={aiConsent} onChange={(event) => setAiConsent(event.target.checked)} className="mt-1" /> I agree to send these fictional notes to Cloudflare Workers AI for this request. I will not send real patient or personal health information.</label>
            <button type="button" onClick={explainWithAI} disabled={!aiConsent || aiLoading} className="mt-4 rounded-lg bg-teal-700 px-5 py-3 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-50">{aiLoading ? 'Generating…' : 'Generate an AI-organized note'}</button>
            {aiError && <p className="mt-3 text-sm text-red-700" role="alert">{aiError}</p>}
            {aiSummary && <div className="mt-4 whitespace-pre-wrap rounded-xl border border-teal-200 bg-white p-5 text-sm leading-7 text-slate-800" aria-live="polite"><strong>Model output · organizational draft only</strong>{'\n'}{aiSummary}</div>}
          </section>
        </div>
      </main>
    </div>
  );
}
