export type DemoClinician = 'assigned' | 'other';
export type MockRequest = 'review-notes' | 'follow-up' | 'pharmacy-review';
export type DemoHandoff = {
  summary: string;
  sent: boolean;
  reviewed: boolean;
  requests: MockRequest[];
};

export const ARABIC_EXAMPLE_NOTES = {
  concern: 'شخص في حالة وهمية بيحضّر ملاحظاته عن كحة ناشفة.',
  timeline: 'بدأت من تلات أيام وبتزيد بالليل.',
  medicines: 'بيذكر إنه مابياخدش أدوية بانتظام.',
  questions: 'إيه الملاحظات اللي أشاركها في الزيارة؟',
};

export const MOCK_HISTORY = [
  { date: '2026-11-19', title: 'Intake notes added', arabic: 'تم تسجيل ملاحظات الزيارة الأولى' },
  { date: '2026-11-25', title: 'Medicine list reviewed by the fictional patient', arabic: 'راجع المريض الوهمي قائمة الأدوية' },
  { date: '2026-12-02', title: 'Prepared a question for the next visit', arabic: 'حضّر سؤال للزيارة الجاية' },
] as const;

export const MOCK_REQUESTS: { id: MockRequest; label: string }[] = [
  { id: 'review-notes', label: 'Simulate a clinician request to review a test report' },
  { id: 'follow-up', label: 'Simulate a follow-up appointment request' },
  { id: 'pharmacy-review', label: 'Simulate a pharmacist review request' },
];

export function startDemoHandoff(summary: string): DemoHandoff | null {
  const supplied = summary.trim();
  return supplied ? { summary: supplied, sent: false, reviewed: false, requests: [] } : null;
}

export function sendDemoHandoff(handoff: DemoHandoff): DemoHandoff {
  return handoff.sent ? handoff : { ...handoff, sent: true };
}

export function getClinicianHandoff(handoff: DemoHandoff, clinician: DemoClinician): DemoHandoff | null {
  return handoff.sent && clinician === 'assigned' ? handoff : null;
}

export function reviewDemoHandoff(handoff: DemoHandoff, clinician: DemoClinician): DemoHandoff {
  return getClinicianHandoff(handoff, clinician) && !handoff.reviewed
    ? { ...handoff, reviewed: true } : handoff;
}

export function addDemoRequest(handoff: DemoHandoff, clinician: DemoClinician, request: MockRequest): DemoHandoff {
  if (!getClinicianHandoff(handoff, clinician) || !handoff.reviewed || handoff.requests.includes(request)) {
    return handoff;
  }
  return { ...handoff, requests: [...handoff.requests, request] };
}
