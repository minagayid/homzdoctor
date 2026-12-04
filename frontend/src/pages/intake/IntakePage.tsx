import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, ClipboardList, Info, PhoneCall } from 'lucide-react';
import { Badge, Button, Card } from '../../components/ui';
import { PageHeader } from '../../components/layout/PageHeader';
import { IntakeLanguageDropdown } from '../../components/intake/LanguageDropdown';
import { intakeApi } from '../../api';
import { PATHS } from '../../routes/paths';
import { cn } from '../../lib/utils';
import {
  INTAKE_LOCALES,
  INTAKE_RISK_FACTOR_KEYS,
  INTAKE_SYMPTOM_KEYS,
  INTAKE_LOCALE_STORAGE_KEY,
  INTAKE_VITAL_LABEL_KEYS,
  isIntakeLocale,
  ruleLabelFor,
  stateStrings,
  stringsFor,
  type IntakeLocale,
  type IntakeStrings,
} from '../../lib/intakeI18n';
import type { IntakeCreate, IntakeResult, IntakeSymptomInput } from '../../types/api';

type Step = 1 | 2 | 3;

type DraftSymptom = {
  id: string; // checklist key or `other:<n>`
  key: string; // canonical engine key ('' for free text)
  name: string; // display name in the form language
  onsetDays?: number;
  severity?: number;
};

type VitalKey =
  | 'temperatureC'
  | 'spo2'
  | 'systolicBp'
  | 'diastolicBp'
  | 'heartRate'
  | 'respiratoryRate';

const VITAL_KEYS: VitalKey[] = [
  'temperatureC',
  'spo2',
  'systolicBp',
  'diastolicBp',
  'heartRate',
  'respiratoryRate',
];

const STATE_TONE: Record<string, { banner: string; icon: typeof AlertTriangle }> = {
  EMERGENCY_NOW: {
    banner: 'border-red-300 bg-red-50 text-red-900',
    icon: PhoneCall,
  },
  HUMAN_REVIEW_REQUIRED: {
    banner: 'border-amber-300 bg-amber-50 text-amber-900',
    icon: AlertTriangle,
  },
  LOW_RISK_INFORMATION_ONLY: {
    banner: 'border-emerald-300 bg-emerald-50 text-emerald-900',
    icon: CheckCircle2,
  },
  INSUFFICIENT_DATA: {
    banner: 'border-slate-300 bg-slate-50 text-slate-800',
    icon: Info,
  },
  MODEL_UNAVAILABLE: {
    banner: 'border-slate-300 bg-slate-50 text-slate-800',
    icon: Info,
  },
};

function symptomLabel(key: string, t: IntakeStrings): string {
  return t[`symptom_${key}` as keyof IntakeStrings] as string;
}

function riskLabel(key: string, t: IntakeStrings): string {
  return t[`risk_${key}` as keyof IntakeStrings] as string;
}

function vitalLabel(key: VitalKey, t: IntakeStrings): string {
  return t[INTAKE_VITAL_LABEL_KEYS[key]];
}

export function IntakePage() {
  const [locale, setLocale] = useState<IntakeLocale>('ar');
  const [step, setStep] = useState<Step>(1);
  const [selected, setSelected] = useState<Record<string, DraftSymptom>>({});
  const [otherText, setOtherText] = useState('');
  const [vitals, setVitals] = useState<Partial<Record<VitalKey, number>>>({});
  const [riskFactors, setRiskFactors] = useState<string[]>([]);
  const [notes, setNotes] = useState('');
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [result, setResult] = useState<IntakeResult | null>(null);
  const [requestingDraft, setRequestingDraft] = useState(false);
  const [draftError, setDraftError] = useState('');

  const t = stringsFor(locale);
  const dir = INTAKE_LOCALES.find((entry) => entry.code === locale)?.dir ?? 'ltr';

  // Arabic-first default; restore the saved language when present.
  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(INTAKE_LOCALE_STORAGE_KEY);
      if (isIntakeLocale(saved)) setLocale(saved);
    } catch {
      // Language preference is optional.
    }
  }, []);

  useEffect(() => {
    try {
      window.localStorage.setItem(INTAKE_LOCALE_STORAGE_KEY, locale);
    } catch {
      // Language preference is optional.
    }
  }, [locale]);

  const symptoms = Object.values(selected);
  const canProceed = symptoms.length > 0 || notes.trim().length > 0;

  function toggleSymptom(key: string) {
    setSelected((prev) => {
      const next = { ...prev };
      if (next[key]) {
        delete next[key];
      } else {
        next[key] = { id: key, key, name: symptomLabel(key, t) };
      }
      return next;
    });
  }

  function updateSymptom(id: string, patch: Partial<DraftSymptom>) {
    setSelected((prev) => ({ ...prev, [id]: { ...prev[id], ...patch } }));
  }

  function removeSymptom(id: string) {
    setSelected((prev) => {
      const next = { ...prev };
      delete next[id];
      return next;
    });
  }

  function addOtherSymptom() {
    const name = otherText.trim();
    if (!name) return;
    const id = `other:${Date.now()}`;
    setSelected((prev) => ({ ...prev, [id]: { id, key: '', name } }));
    setOtherText('');
  }

  function toggleRiskFactor(key: string) {
    setRiskFactors((prev) =>
      prev.includes(key) ? prev.filter((item) => item !== key) : [...prev, key],
    );
  }

  function buildPayload(): IntakeCreate {
    const payloadSymptoms: IntakeSymptomInput[] = symptoms.map((s) => ({
      key: s.key,
      name: s.name,
      onsetDays: s.onsetDays ?? null,
      severity: s.severity ?? null,
    }));
    const payloadVitals: Record<string, number> = {};
    for (const key of VITAL_KEYS) {
      if (vitals[key] !== undefined) payloadVitals[key] = vitals[key] as number;
    }
    return {
      symptoms: payloadSymptoms,
      vitals: payloadVitals,
      riskFactors,
      notes: notes.trim(),
      language: locale === 'ar' ? 'ar' : 'en',
    };
  }

  async function submit() {
    setSubmitting(true);
    setSubmitError('');
    try {
      const created = await intakeApi.submit(buildPayload());
      setResult(created);
      setStep(3);
    } catch {
      setSubmitError(t.submitError);
    } finally {
      setSubmitting(false);
    }
  }

  /** Piece 2 — request the AI draft for the submitted intake. */
  async function requestDraft() {
    if (!result || requestingDraft) return;
    setRequestingDraft(true);
    setDraftError('');
    try {
      const data = await intakeApi.requestModelDraft(result.recordId);
      setResult((prev) =>
        prev ? { ...prev, modelDraft: data.modelDraft, summary: data.summary } : prev,
      );
    } catch {
      setDraftError(t.modelDraftUnavailable);
    } finally {
      setRequestingDraft(false);
    }
  }

  function reset() {
    setSelected({});
    setOtherText('');
    setVitals({});
    setRiskFactors([]);
    setNotes('');
    setFormError('');
    setSubmitError('');
    setDraftError('');
    setResult(null);
    setStep(1);
  }

  const state = result?.state ?? '';
  const stateTone = STATE_TONE[state] ?? STATE_TONE.INSUFFICIENT_DATA;
  const StateIcon = stateTone.icon;
  const stateCopy = result ? stateStrings(result.state, locale) : null;

  return (
    <div dir={dir} className="mx-auto max-w-3xl px-6 py-6">
      <PageHeader
        title={t.pageTitle}
        subtitle={t.pageSubtitle}
        icon={ClipboardList}
        actions={<IntakeLanguageDropdown locale={locale} onLocaleChange={setLocale} />}
      />

      {/* Safety labels — always visible on this page. */}
      <div className="mt-4 flex flex-wrap gap-2">
        <Badge tone="amber">{t.demoLabel}</Badge>
        <Badge tone="gray">{t.unverifiedLabel}</Badge>
      </div>

      {/* Step indicator */}
      <ol className="mt-6 flex items-center gap-2 text-sm">
        {([1, 2, 3] as Step[]).map((n) => (
          <li key={n} className="flex items-center gap-2">
            <span
              className={cn(
                'flex h-7 w-7 items-center justify-center rounded-full text-xs font-bold',
                step === n
                  ? 'bg-teal-600 text-white'
                  : step > n
                    ? 'bg-teal-100 text-teal-700'
                    : 'bg-slate-200 text-slate-600',
              )}
            >
              {n}
            </span>
            <span className={step === n ? 'font-semibold text-slate-900' : 'text-slate-500'}>
              {n === 1 ? t.stepSymptoms : n === 2 ? t.stepReview : t.stepResult}
            </span>
            {n < 3 && <span className="mx-1 text-slate-300">—</span>}
          </li>
        ))}
      </ol>

      {step === 1 && (
        <div className="mt-6 space-y-6">
          <Card>
            <h2 className="text-lg font-semibold text-slate-900">{t.symptomsTitle}</h2>
            <p className="mt-1 text-sm text-slate-500">{t.symptomsHint}</p>
            <div className="mt-4 flex flex-wrap gap-2">
              {INTAKE_SYMPTOM_KEYS.map((key) => {
                const active = Boolean(selected[key]);
                return (
                  <button
                    key={key}
                    type="button"
                    aria-pressed={active}
                    onClick={() => toggleSymptom(key)}
                    className={cn(
                      'rounded-full border px-3 py-2 text-sm font-medium transition',
                      active
                        ? 'border-teal-600 bg-teal-50 text-teal-800'
                        : 'border-slate-300 bg-white text-slate-700 hover:border-slate-400',
                    )}
                  >
                    {symptomLabel(key, t)}
                  </button>
                );
              })}
            </div>

            {/* Per-symptom onset + severity, editable here and on the review step. */}
            {symptoms.length > 0 && (
              <div className="mt-5 space-y-3">
                {symptoms.map((s) => (
                  <div
                    key={s.id}
                    className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3"
                  >
                    <p className="min-w-32 flex-1 text-sm font-semibold text-slate-800">
                      {s.name}
                    </p>
                    <label className="text-xs text-slate-500">
                      {t.onsetLabel}
                      <input
                        type="number"
                        min={0}
                        max={3650}
                        value={s.onsetDays ?? ''}
                        onChange={(e) =>
                          updateSymptom(s.id, {
                            onsetDays: e.target.value === '' ? undefined : Number(e.target.value),
                          })
                        }
                        className="mt-1 block w-24 rounded-lg border border-slate-300 px-2 py-1.5 text-sm outline-none focus:border-teal-500"
                      />
                    </label>
                    <label className="text-xs text-slate-500">
                      {t.severityLabel}
                      <input
                        type="number"
                        min={0}
                        max={10}
                        value={s.severity ?? ''}
                        onChange={(e) =>
                          updateSymptom(s.id, {
                            severity: e.target.value === '' ? undefined : Number(e.target.value),
                          })
                        }
                        className="mt-1 block w-24 rounded-lg border border-slate-300 px-2 py-1.5 text-sm outline-none focus:border-teal-500"
                      />
                    </label>
                    <button
                      type="button"
                      onClick={() => removeSymptom(s.id)}
                      className="text-sm font-medium text-red-600 hover:text-red-700"
                    >
                      {t.removeButton}
                    </button>
                  </div>
                ))}
              </div>
            )}

            <div className="mt-5">
              <label className="block text-sm font-medium text-slate-700">
                {t.otherSymptomLabel}
                <span className="mt-1 flex gap-2">
                  <input
                    type="text"
                    value={otherText}
                    onChange={(e) => setOtherText(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        addOtherSymptom();
                      }
                    }}
                    placeholder={t.otherSymptomPlaceholder}
                    className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-teal-500"
                  />
                  <Button
                    type="button"
                    variant="outline"
                    onClick={addOtherSymptom}
                    disabled={!otherText.trim()}
                  >
                    {t.addSymptomButton}
                  </Button>
                </span>
              </label>
            </div>
          </Card>

          <Card>
            <h2 className="text-lg font-semibold text-slate-900">{t.vitalsTitle}</h2>
            <p className="mt-1 text-sm text-slate-500">{t.vitalsHint}</p>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
              {VITAL_KEYS.map((key) => (
                <label key={key} className="block text-sm font-medium text-slate-700">
                  {vitalLabel(key, t)}
                  <input
                    type="number"
                    step="any"
                    value={vitals[key] ?? ''}
                    onChange={(e) =>
                      setVitals((prev) => ({
                        ...prev,
                        [key]: e.target.value === '' ? undefined : Number(e.target.value),
                      }))
                    }
                    className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-teal-500"
                  />
                </label>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="text-lg font-semibold text-slate-900">{t.riskTitle}</h2>
            <p className="mt-1 text-sm text-slate-500">{t.riskHint}</p>
            <div className="mt-4 flex flex-wrap gap-2">
              {INTAKE_RISK_FACTOR_KEYS.map((key) => {
                const active = riskFactors.includes(key);
                return (
                  <button
                    key={key}
                    type="button"
                    aria-pressed={active}
                    onClick={() => toggleRiskFactor(key)}
                    className={cn(
                      'rounded-full border px-3 py-2 text-sm font-medium transition',
                      active
                        ? 'border-teal-600 bg-teal-50 text-teal-800'
                        : 'border-slate-300 bg-white text-slate-700 hover:border-slate-400',
                    )}
                  >
                    {riskLabel(key, t)}
                  </button>
                );
              })}
            </div>
          </Card>

          <Card>
            <label className="block text-sm font-medium text-slate-700">
              {t.notesLabel}
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                rows={3}
                placeholder={t.notesPlaceholder}
                className="mt-2 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-teal-500"
              />
            </label>
          </Card>

          {formError && <p className="text-sm font-medium text-red-600">{formError}</p>}
          <div className="flex justify-end">
            <Button
              type="button"
              onClick={() => {
                if (!canProceed) {
                  setFormError(t.noSymptomsError);
                  return;
                }
                setFormError('');
                setStep(2);
              }}
            >
              {t.nextButton}
            </Button>
          </div>
        </div>
      )}

      {step === 2 && (
        <div className="mt-6 space-y-6">
          <Card>
            <h2 className="text-lg font-semibold text-slate-900">{t.reviewTitle}</h2>
            <p className="mt-1 text-sm text-slate-500">{t.reviewHint}</p>
            <ul className="mt-4 space-y-3">
              {symptoms.map((s) => (
                <li
                  key={s.id}
                  className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3"
                >
                  <p className="min-w-32 flex-1 text-sm font-semibold text-slate-800">{s.name}</p>
                  <label className="text-xs text-slate-500">
                    {t.onsetLabel}
                    <input
                      type="number"
                      min={0}
                      max={3650}
                      value={s.onsetDays ?? ''}
                      onChange={(e) =>
                        updateSymptom(s.id, {
                          onsetDays: e.target.value === '' ? undefined : Number(e.target.value),
                        })
                      }
                      className="mt-1 block w-24 rounded-lg border border-slate-300 px-2 py-1.5 text-sm outline-none focus:border-teal-500"
                    />
                  </label>
                  <label className="text-xs text-slate-500">
                    {t.severityLabel}
                    <input
                      type="number"
                      min={0}
                      max={10}
                      value={s.severity ?? ''}
                      onChange={(e) =>
                        updateSymptom(s.id, {
                          severity: e.target.value === '' ? undefined : Number(e.target.value),
                        })
                      }
                      className="mt-1 block w-24 rounded-lg border border-slate-300 px-2 py-1.5 text-sm outline-none focus:border-teal-500"
                    />
                  </label>
                  <button
                    type="button"
                    onClick={() => removeSymptom(s.id)}
                    className="text-sm font-medium text-red-600 hover:text-red-700"
                  >
                    {t.removeButton}
                  </button>
                </li>
              ))}
              {symptoms.length === 0 && (
                <li className="text-sm text-slate-500">{t.noSymptomsError}</li>
              )}
            </ul>
            {notes.trim() && (
              <p className="mt-4 whitespace-pre-wrap rounded-xl bg-slate-50 p-3 text-sm text-slate-700">
                {notes.trim()}
              </p>
            )}
          </Card>
          {submitError && <p className="text-sm font-medium text-red-600">{submitError}</p>}
          <div className="flex justify-between">
            <Button type="button" variant="outline" onClick={() => setStep(1)}>
              {t.backButton}
            </Button>
            <Button type="button" loading={submitting} onClick={submit}>
              {submitting ? t.submittingButton : t.submitButton}
            </Button>
          </div>
        </div>
      )}

      {step === 3 && result && stateCopy && (
        <div className="mt-6 space-y-6">
          <h2 className="text-xl font-bold text-slate-900">{t.resultTitle}</h2>
          <Card className={cn('border', stateTone.banner)}>
            <div className="flex items-start gap-3">
              <StateIcon className="mt-0.5 h-6 w-6 shrink-0" />
              <div>
                <h2 className="text-lg font-bold">{stateCopy.title}</h2>
                <p className="mt-1 text-sm">{stateCopy.desc}</p>
              </div>
            </div>
            {result.emergency && (
              <p className="mt-4 rounded-xl bg-white/70 p-3 text-sm font-semibold">
                {t.emergencyCallNow}
              </p>
            )}
            <p className="mt-4 text-sm">{t.doctorReviewNote}</p>
            <p className="mt-1 text-sm font-medium">{t.recordedNote}</p>
          </Card>

          {result.matchedRules.length > 0 && (
            <Card>
              <h2 className="text-lg font-semibold text-slate-900">{t.matchedRulesTitle}</h2>
              <ul className="mt-3 list-disc space-y-1 ps-5 text-sm text-slate-700">
                {result.matchedRules.map((rule) => (
                  <li key={rule.id}>
                    <span className="font-mono text-xs text-slate-500">{rule.id}</span>{' '}
                    {ruleLabelFor(rule.id, locale)}
                  </li>
                ))}
              </ul>
            </Card>
          )}

          <Card>
            <h2 className="text-lg font-semibold text-slate-900">{t.summaryTitle}</h2>
            <p className="mt-1 text-xs text-slate-500">
              {t.demoLabel} · {t.unverifiedLabel}
            </p>
            <pre className="mt-3 whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-3 font-sans text-sm text-slate-700">
              {result.summary}
            </pre>
          </Card>

          {/* Piece 2 — AI draft guidance (request-only, unverified). */}
          <Card>
            <h2 className="text-lg font-semibold text-slate-900">{t.modelDraftTitle}</h2>
            <p className="mt-1 text-xs text-slate-500">
              {t.demoLabel} · {t.unverifiedLabel}
            </p>
            {result.modelDraft?.status === 'ok' && result.modelDraft.text ? (
              <>
                <p className="mt-3 whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-3 text-sm text-slate-700">
                  {result.modelDraft.text}
                </p>
                <p className="mt-2 text-xs text-slate-500">{t.modelDraftNote}</p>
              </>
            ) : result.modelDraft?.status === 'unavailable' ? (
              <p className="mt-3 text-sm text-slate-700">{t.modelDraftUnavailable}</p>
            ) : result.modelDraft?.status === 'skipped' ? (
              <p className="mt-3 text-sm text-slate-700">{t.modelDraftSkipped}</p>
            ) : (
              <div className="mt-3">
                <Button
                  type="button"
                  variant="outline"
                  loading={requestingDraft}
                  onClick={requestDraft}
                >
                  {requestingDraft ? t.modelDraftRequesting : t.modelDraftRequestButton}
                </Button>
                {draftError && (
                  <p className="mt-2 text-sm text-slate-700">{draftError}</p>
                )}
              </div>
            )}
          </Card>

          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="outline" onClick={reset}>
              {t.againButton}
            </Button>
            <Link to={PATHS.records}>
              <Button type="button" variant="outline">
                {t.viewRecordsButton}
              </Button>
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
