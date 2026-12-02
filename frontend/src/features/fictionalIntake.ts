import { startDemoHandoff } from './visitHandoff';

export const intakeSections = ['concern', 'timeline', 'medicines', 'questions', 'unassigned'] as const;
export type IntakeSection = typeof intakeSections[number];
export type IntakeLocale = 'en' | 'ar';
export type IntakeDecisions = Readonly<Partial<Record<number, IntakeSection>>>;

type SampleLine = Readonly<{ text: string; section: IntakeSection }>;

export const intakeBenchmark = {
  notebook: 'https://www.kaggle.com/code/minagayid/homzdoctor-expanded-bilingual-intake-gpu/output?scriptVersionId=377261123',
  version: '377261123',
  heldOut: 120,
  macroF1: { candidate: '0.8779', baseline: '0.7950' },
  arabicF1: { candidate: '0.8616', baseline: '0.7428' },
  unassignedFalsePlacements: 9,
} as const;

// Authored for this preview. These lines and their starting labels are not Kaggle outputs.
const examples: Record<IntakeLocale, readonly SampleLine[]> = {
  en: [
    { text: 'I’m preparing fictional notes for a visit.', section: 'concern' },
    { text: '  It started last Tuesday.  ', section: 'unassigned' },
    { text: 'I want to ask what details to bring.', section: 'unassigned' },
    { text: 'The fictional notebook has a blue cover.', section: 'unassigned' },
  ],
  ar: [
    { text: 'بحضّر ملاحظات خيالية للزيارة.', section: 'concern' },
    { text: '  الموضوع بدأ يوم التلات اللي فات.  ', section: 'unassigned' },
    { text: 'عايز أسأل أجيب معايا إيه من ملاحظات.', section: 'unassigned' },
    { text: 'لون غلاف الدفتر الخيالي أزرق.', section: 'unassigned' },
  ],
};

export function getIntakeLines(locale: IntakeLocale, decisions: IntakeDecisions) {
  return examples[locale].map((line, index) => ({
    ...line,
    number: index + 1,
    decision: line.section === 'unassigned' ? decisions[index + 1] : undefined,
  }));
}

export function prepareIntakeHandoff(locale: IntakeLocale, decisions: IntakeDecisions) {
  const lines = getIntakeLines(locale, decisions);
  if (lines.some(({ section, decision }) =>
    section === 'unassigned' && (decision === undefined || !intakeSections.includes(decision)),
  )) return null;

  const handoff = startDemoHandoff(lines.map(({ text }) => text).join('\n'));
  return handoff ? { ...handoff, lines, locale } : null;
}
