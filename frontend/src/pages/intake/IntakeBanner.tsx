import { AlertTriangle, CheckCircle2, Info, PhoneCall } from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { cn } from '../../lib/utils';
import { stateStrings, stringsFor, type IntakeLocale } from '../../lib/intakeI18n';
import type { IntakeResult } from '../../types/api';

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

export function IntakeBanner({ locale, result }: {
  locale: IntakeLocale;
  result: Pick<IntakeResult, 'state' | 'emergency'>;
}) {
  const t = stringsFor(locale);
  const stateTone = STATE_TONE[result.state] ?? STATE_TONE.INSUFFICIENT_DATA;
  const StateIcon = stateTone.icon;
  const stateCopy = stateStrings(result.state, locale);
  return (
    <Card role={result.emergency ? 'alert' : 'status'} className={cn('border', stateTone.banner)}>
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
  );
}
