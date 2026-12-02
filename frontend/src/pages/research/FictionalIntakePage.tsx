import { useState } from 'react';
import { Link } from 'react-router-dom';
import { PATHS } from '../../routes/paths';
import { getIntakeLines, intakeBenchmark, intakeSections, prepareIntakeHandoff } from '../../features/fictionalIntake';
import type { IntakeDecisions, IntakeLocale, IntakeSection } from '../../features/fictionalIntake';
import { getClinicianHandoff, reviewDemoHandoff, sendDemoHandoff } from '../../features/visitHandoff';
import type { DemoClinician } from '../../features/visitHandoff';

const copy = {
  en: {
    back: 'Back to visit notes', title: 'Fictional intake review', demo: 'Fictional simulation · browser session only',
    benchmark: 'E5 benchmark', heldOut: 'held-out fictional lines', falsePlacements: 'unassigned lines placed in the wrong section',
    overall: 'Overall macro F1', arabic: 'Arabic macro F1', candidate: 'E5', baseline: 'Baseline',
    source: 'Kaggle run', provenance: 'The saved Kaggle run provides aggregate scores. The example below uses authored practice lines.',
    sample: 'Authored practice example', sampleHelp: 'Practice rows have fixed starting labels. Choose a section for each unassigned line or explicitly keep it unassigned.',
    pending: 'Choose a section', choose: 'Review line', send: 'Simulate handoff to assigned clinician',
    patient: 'Fictional patient', assigned: 'Assigned mock clinician', other: 'Other mock clinician', role: 'Simulated view',
    original: 'Original transcript', review: 'Record mock review', reviewed: 'Mock review recorded.',
    waiting: 'Waiting for mock review.', noCase: 'This mock clinician has no assigned case.', reset: 'Reset example',
    sent: 'Fictional handoff sent in this browser.', remaining: 'Lines awaiting review',
    sections: { concern: 'Main concern', timeline: 'Timeline and details', medicines: 'Medicines and other notes',
      questions: 'Questions for a clinician', unassigned: 'Unassigned', retained: 'Kept unassigned after review' },
  },
  ar: {
    back: 'الرجوع لملاحظات الزيارة', title: 'مراجعة الملاحظات الخيالية', demo: 'محاكاة خيالية · داخل جلسة المتصفح فقط',
    benchmark: 'نتائج اختبار E5', heldOut: 'سطر خيالي في مجموعة الاختبار المستقلة',
    falsePlacements: 'سطور كان المفروض تفضل من غير تصنيف واتصنّفت بالخطأ', overall: 'متوسط F1 لكل اللغات', arabic: 'متوسط F1 بالعربي',
    candidate: 'E5', baseline: 'خط الأساس', source: 'تشغيل Kaggle',
    provenance: 'تشغيل Kaggle فيه النتائج الإجمالية. السطور اللي تحت أمثلة خيالية مكتوبة للمراجعة.',
    sample: 'مثال خيالي للتدريب على المراجعة', sampleHelp: 'التصنيف الأولي ثابت في المثال. اختار قسم لكل سطر من غير تصنيف أو أكّد إنك هتسيبه من غير تصنيف.',
    pending: 'اختار قسم', choose: 'راجع السطر', send: 'حاكِ التسليم للطبيب التجريبي المعيّن',
    patient: 'المريض الخيالي', assigned: 'الطبيب التجريبي المعيّن', other: 'طبيب تجريبي آخر', role: 'العرض التجريبي',
    original: 'النص الأصلي', review: 'سجّل مراجعة تجريبية', reviewed: 'تم تسجيل المراجعة التجريبية.',
    waiting: 'في انتظار المراجعة التجريبية.', noCase: 'مفيش حالة معيّنة للطبيب ده.', reset: 'إعادة المثال',
    sent: 'تم التسليم الخيالي داخل المتصفح.', remaining: 'سطور في انتظار المراجعة',
    sections: { concern: 'المشكلة الرئيسية', timeline: 'التوقيت والتفاصيل', medicines: 'الأدوية وملاحظات أخرى',
      questions: 'أسئلة للطبيب', unassigned: 'من غير تصنيف', retained: 'اتساب من غير تصنيف بعد المراجعة' },
  },
} as const;

const button = 'rounded-lg border border-teal-200 px-3 py-2 text-sm font-medium text-teal-800 hover:bg-teal-50 disabled:opacity-50';
const card = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7';
const select = 'rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm';
type View = 'patient' | DemoClinician;
type Handoff = NonNullable<ReturnType<typeof prepareIntakeHandoff>>;

export default function FictionalIntakePage() {
  const [locale, setLocale] = useState<IntakeLocale>('en');
  const [view, setView] = useState<View>('patient');
  const [decisions, setDecisions] = useState<IntakeDecisions>({});
  const [handoff, setHandoff] = useState<Handoff | null>(null);
  const t = copy[locale];
  const metrics = intakeBenchmark;
  const lines = getIntakeLines(locale, decisions);
  const remaining = lines.filter(({ section, decision }) => section === 'unassigned' && !decision).length;
  const clinicianCase = handoff && view !== 'patient' ? getClinicianHandoff(handoff, view) : null;

  function reset(nextLocale: IntakeLocale) {
    setLocale(nextLocale);
    setView('patient');
    setDecisions({});
    setHandoff(null);
  }

  function send() {
    const draft = prepareIntakeHandoff(locale, decisions);
    if (draft) setHandoff(sendDemoHandoff(draft));
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900" lang={locale} dir={locale === 'ar' ? 'rtl' : 'ltr'}>
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-5 sm:px-6">
          <Link to={PATHS.visitSummary} className="text-sm font-medium text-teal-700 hover:underline">{t.back}</Link>
          <div className="flex gap-2">
            <button type="button" lang="en" className={button} aria-pressed={locale === 'en'} onClick={() => reset('en')} disabled={locale === 'en'}>English</button>
            <button type="button" lang="ar" className={button} aria-pressed={locale === 'ar'} onClick={() => reset('ar')} disabled={locale === 'ar'}>العربية</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-4xl space-y-6 px-4 py-10 sm:px-6 sm:py-14">
        <div>
          <p className="mb-3 text-sm font-semibold text-teal-700">{t.demo}</p>
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">{t.title}</h1>
        </div>
        <section className={card} aria-labelledby="benchmark-heading">
          <h2 id="benchmark-heading" className="text-xl font-semibold">{t.benchmark}</h2>
          <p className="mt-2 text-sm text-slate-700">{metrics.heldOut} {t.heldOut} · {metrics.unassignedFalsePlacements} {t.falsePlacements}</p>
          <table className="mt-3 w-full text-start text-sm">
            <thead><tr className="border-b border-slate-200"><td /><th scope="col" className="p-2 text-start">{t.candidate}</th><th scope="col" className="p-2 text-start">{t.baseline}</th></tr></thead>
            <tbody>
              <tr><th scope="row" className="py-2 text-start font-medium">{t.overall}</th><td className="p-2"><bdi>{metrics.macroF1.candidate}</bdi></td><td className="p-2"><bdi>{metrics.macroF1.baseline}</bdi></td></tr>
              <tr><th scope="row" className="py-2 text-start font-medium">{t.arabic}</th><td className="p-2"><bdi>{metrics.arabicF1.candidate}</bdi></td><td className="p-2"><bdi>{metrics.arabicF1.baseline}</bdi></td></tr>
            </tbody>
          </table>
          <p className="mt-2 text-sm text-slate-600">{t.provenance}{' '}
            <a className="font-medium text-teal-700 underline" href={metrics.notebook}>{t.source} <bdi>{metrics.version}</bdi></a>
          </p>
        </section>
        <section className={card} aria-labelledby="example-heading">
          <h2 id="example-heading" className="text-xl font-semibold">{t.sample}</h2>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <label htmlFor="intake-view" className="text-sm font-medium">{t.role}</label>
            <select id="intake-view" className={select} value={view} onChange={(event) => setView(event.target.value as View)}>
              <option value="patient">{t.patient}</option>
              <option value="assigned">{t.assigned}</option>
              <option value="other">{t.other}</option>
            </select>
            <button type="button" className={button} onClick={() => reset(locale)}>{t.reset}</button>
          </div>
          {view === 'patient' && (
            <>
              <p className="mt-4 text-sm text-slate-700">{t.sampleHelp}</p>
              <ol className="mt-3 divide-y divide-slate-200">
                {lines.map(({ number, text, section, decision }) => (
                  <li key={number} className="py-3">
                    <p dir="auto" className="whitespace-pre-wrap text-sm text-slate-900">{text}</p>
                    <p className="mt-1 text-sm text-slate-600">{t.sections[section]}</p>
                    {section === 'unassigned' && (
                      <select aria-label={t.choose + ' ' + number} className={`mt-2 ${select}`} value={decision ?? ''} disabled={!!handoff}
                        onChange={(event) => setDecisions({ ...decisions, [number]: event.target.value as IntakeSection })}>
                        <option value="" disabled>{t.pending}</option>
                        {intakeSections.map((item) => <option key={item} value={item}>{item === 'unassigned' ? t.sections.retained : t.sections[item]}</option>)}
                      </select>
                    )}
                  </li>
                ))}
              </ol>
              <p className="mt-3 text-sm text-slate-600" role="status">{handoff ? t.sent : `${t.remaining} · ${remaining}`}</p>
              <button type="button" className={`mt-3 ${button}`} disabled={remaining > 0 || !!handoff} onClick={send}>{t.send}</button>
            </>
          )}
          {view !== 'patient' && (clinicianCase ? (
            <div className="mt-4 space-y-3">
              <p className="text-sm text-slate-600" role="status">{clinicianCase.reviewed ? t.reviewed : t.waiting}</p>
              <h3 className="font-medium">{t.original}</h3>
              <pre dir="auto" className="whitespace-pre-wrap break-words rounded-lg bg-slate-50 p-4 font-sans text-sm">{clinicianCase.summary}</pre>
              <ol className="list-inside list-decimal space-y-1 text-sm text-slate-700">
                {clinicianCase.lines.map(({ number, section, decision }) => (
                  <li key={number}>{decision === 'unassigned' ? t.sections.retained : t.sections[decision ?? section]}</li>
                ))}
              </ol>
              {!clinicianCase.reviewed && (
                <button type="button" className={button}
                  onClick={() => setHandoff(reviewDemoHandoff(clinicianCase, view))}>{t.review}</button>
              )}
            </div>
          ) : <p className="mt-4 text-sm text-slate-600" role="status">{t.noCase}</p>)}
        </section>
      </main>
    </div>
  );
}
