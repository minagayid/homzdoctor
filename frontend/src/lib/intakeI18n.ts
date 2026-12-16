/**
 * Piece 1 — intake UI strings in 7 languages: English, Arabic, Spanish,
 * German, Russian, Chinese (Simplified) and Hindi.
 *
 * Mirrors Innovator's i18n pattern (LOCALES table, `stringsFor`, no English
 * fallback): every key must exist in every locale, and the vitest suite
 * asserts that. The form defaults to Arabic (`ar`).
 *
 * Rule labels (`rule_<ID>`) cover every rule the deterministic Safety Engine
 * v1 can emit; the backend test suite cross-checks the ids.
 */

export type IntakeLocale = 'en' | 'ar' | 'es' | 'de' | 'ru' | 'zh' | 'hi';

export const INTAKE_LOCALES: Array<{
  code: IntakeLocale;
  label: string;
  dir: 'ltr' | 'rtl';
}> = [
  { code: 'en', label: 'English', dir: 'ltr' },
  { code: 'ar', label: 'العربية', dir: 'rtl' },
  { code: 'es', label: 'Español', dir: 'ltr' },
  { code: 'de', label: 'Deutsch', dir: 'ltr' },
  { code: 'ru', label: 'Русский', dir: 'ltr' },
  { code: 'zh', label: '中文', dir: 'ltr' },
  { code: 'hi', label: 'हिन्दी', dir: 'ltr' },
];

export function isIntakeLocale(value: unknown): value is IntakeLocale {
  return (
    value === 'en' ||
    value === 'ar' ||
    value === 'es' ||
    value === 'de' ||
    value === 'ru' ||
    value === 'zh' ||
    value === 'hi'
  );
}

export const INTAKE_LOCALE_STORAGE_KEY = 'homzdoctor-intake-locale-v1';

/** Checklist symptom ids sent to the safety engine as canonical keys. */
export const INTAKE_SYMPTOM_KEYS = [
  'fever',
  'cough',
  'sore_throat',
  'headache',
  'chest_pain',
  'shortness_of_breath',
  'abdominal_pain',
  'vomiting',
  'diarrhoea',
  'dizziness',
  'rash',
  'fatigue',
] as const;

export const INTAKE_RISK_FACTOR_KEYS = [
  'age_65_plus',
  'pregnancy',
  'diabetes',
  'heart_disease',
  'immunocompromised',
  'asthma_copd',
] as const;

/**
 * API (camelCase) vital field → strings-table label key. The page sends the
 * camelCase field to the API but must look the label up by this map — a
 * direct `vital_${field}` lookup would silently miss (e.g. temperatureC
 * vs temperature_c) and render a blank label.
 */
export const INTAKE_VITAL_LABEL_KEYS: Record<string, keyof IntakeStrings> = {
  temperatureC: 'vital_temperature_c',
  spo2: 'vital_spo2',
  systolicBp: 'vital_systolic_bp',
  diastolicBp: 'vital_diastolic_bp',
  heartRate: 'vital_heart_rate',
  respiratoryRate: 'vital_respiratory_rate',
};

export type IntakeStrings = {
  pageTitle: string;
  pageSubtitle: string;
  demoLabel: string;
  unverifiedLabel: string;
  languageLabel: string;
  stepSymptoms: string;
  stepReview: string;
  stepResult: string;
  symptomsTitle: string;
  symptomsHint: string;
  symptom_fever: string;
  symptom_cough: string;
  symptom_sore_throat: string;
  symptom_headache: string;
  symptom_chest_pain: string;
  symptom_shortness_of_breath: string;
  symptom_abdominal_pain: string;
  symptom_vomiting: string;
  symptom_diarrhoea: string;
  symptom_dizziness: string;
  symptom_rash: string;
  symptom_fatigue: string;
  otherSymptomLabel: string;
  otherSymptomPlaceholder: string;
  addSymptomButton: string;
  onsetLabel: string;
  severityLabel: string;
  removeButton: string;
  vitalsTitle: string;
  vitalsHint: string;
  vital_temperature_c: string;
  vital_spo2: string;
  vital_systolic_bp: string;
  vital_diastolic_bp: string;
  vital_heart_rate: string;
  vital_respiratory_rate: string;
  riskTitle: string;
  riskHint: string;
  risk_age_65_plus: string;
  risk_pregnancy: string;
  risk_diabetes: string;
  risk_heart_disease: string;
  risk_immunocompromised: string;
  risk_asthma_copd: string;
  notesLabel: string;
  notesPlaceholder: string;
  reviewTitle: string;
  reviewHint: string;
  noSymptomsError: string;
  backButton: string;
  nextButton: string;
  submitButton: string;
  submittingButton: string;
  submitError: string;
  resultTitle: string;
  stateTitle_EMERGENCY_NOW: string;
  stateTitle_HUMAN_REVIEW_REQUIRED: string;
  stateTitle_LOW_RISK_INFORMATION_ONLY: string;
  stateTitle_INSUFFICIENT_DATA: string;
  stateTitle_MODEL_UNAVAILABLE: string;
  stateDesc_EMERGENCY_NOW: string;
  stateDesc_HUMAN_REVIEW_REQUIRED: string;
  stateDesc_LOW_RISK_INFORMATION_ONLY: string;
  stateDesc_INSUFFICIENT_DATA: string;
  stateDesc_MODEL_UNAVAILABLE: string;
  guidanceTitle: string;
  matchedRulesTitle: string;
  summaryTitle: string;
  doctorReviewNote: string;
  emergencyCallNow: string;
  againButton: string;
  viewRecordsButton: string;
  recordedNote: string;
  modelDraftTitle: string;
  modelDraftRequestButton: string;
  modelDraftRequesting: string;
  modelDraftUnavailable: string;
  modelDraftSkipped: string;
  modelDraftNote: string;
  rule_E01: string;
  rule_E02: string;
  rule_E03: string;
  rule_E04: string;
  rule_E05: string;
  rule_E06: string;
  rule_E07: string;
  rule_E08: string;
  rule_E09: string;
  rule_E10: string;
  rule_E11: string;
  rule_V01: string;
  rule_V02: string;
  rule_V03: string;
  rule_V04: string;
  rule_V05: string;
  rule_H01: string;
  rule_H02: string;
  rule_H03: string;
  rule_H04: string;
  rule_H05: string;
  rule_H06: string;
  rule_H07: string;
  rule_H08: string;
  rule_H09: string;
  rule_H10: string;
  rule_H11: string;
};

export const INTAKE_STRINGS: Record<IntakeLocale, IntakeStrings> = {
  en: {
    pageTitle: 'Symptom intake',
    pageSubtitle:
      'Tell us what you feel. A doctor reviews every intake — this is not a diagnosis.',
    demoLabel: 'SYNTHETIC — DEMO ONLY',
    unverifiedLabel: 'UNVERIFIED — REQUIRES DOCTOR REVIEW',
    languageLabel: 'Language',
    stepSymptoms: 'Symptoms',
    stepReview: 'Review',
    stepResult: 'Result',
    symptomsTitle: 'What symptoms do you have?',
    symptomsHint:
      'Choose all that apply, then add when each started and how strong it is.',
    symptom_fever: 'Fever',
    symptom_cough: 'Cough',
    symptom_sore_throat: 'Sore throat',
    symptom_headache: 'Headache',
    symptom_chest_pain: 'Chest pain',
    symptom_shortness_of_breath: 'Shortness of breath',
    symptom_abdominal_pain: 'Stomach pain',
    symptom_vomiting: 'Nausea / vomiting',
    symptom_diarrhoea: 'Diarrhoea',
    symptom_dizziness: 'Dizziness',
    symptom_rash: 'Rash',
    symptom_fatigue: 'Tiredness / fatigue',
    otherSymptomLabel: 'Another symptom',
    otherSymptomPlaceholder: 'Describe it in your own words…',
    addSymptomButton: 'Add symptom',
    onsetLabel: 'Started (days ago)',
    severityLabel: 'Strength (0–10)',
    removeButton: 'Remove',
    vitalsTitle: 'Vital signs (optional)',
    vitalsHint: 'Only if you measured them — leave blank if you did not.',
    vital_temperature_c: 'Temperature (°C)',
    vital_spo2: 'Blood oxygen (SpO2, %)',
    vital_systolic_bp: 'Blood pressure, upper number',
    vital_diastolic_bp: 'Blood pressure, lower number',
    vital_heart_rate: 'Heart rate (beats per minute)',
    vital_respiratory_rate: 'Breathing rate (breaths per minute)',
    riskTitle: 'Anything that applies to you?',
    riskHint: 'These help the doctor judge urgency. Choose all that apply.',
    risk_age_65_plus: 'Age 65 or older',
    risk_pregnancy: 'Pregnancy',
    risk_diabetes: 'Diabetes',
    risk_heart_disease: 'Heart disease',
    risk_immunocompromised: 'Weakened immune system',
    risk_asthma_copd: 'Asthma or COPD',
    notesLabel: 'Anything else to add?',
    notesPlaceholder:
      'Write in your own words — for example, what makes it better or worse…',
    reviewTitle: 'Check what you entered',
    reviewHint:
      'This is what the doctor will see. Change anything that is wrong before sending.',
    noSymptomsError: 'Choose at least one symptom or write a note.',
    backButton: 'Back',
    nextButton: 'Review',
    submitButton: 'Send to doctor review',
    submittingButton: 'Sending…',
    submitError: 'Could not send the intake. Please try again.',
    resultTitle: 'Intake result',
    stateTitle_EMERGENCY_NOW: 'Emergency — seek emergency care now',
    stateTitle_HUMAN_REVIEW_REQUIRED: 'A doctor must review this',
    stateTitle_LOW_RISK_INFORMATION_ONLY: 'No red flag found — information only',
    stateTitle_INSUFFICIENT_DATA: 'Not enough detail to assess',
    stateTitle_MODEL_UNAVAILABLE: 'Safety check could not run',
    stateDesc_EMERGENCY_NOW:
      'Red-flag signs were found. Do not wait for an appointment.',
    stateDesc_HUMAN_REVIEW_REQUIRED:
      'A clinician needs to look at this before any next step.',
    stateDesc_LOW_RISK_INFORMATION_ONLY:
      'Nothing you reported matches a red flag. This is information only, not a diagnosis.',
    stateDesc_INSUFFICIENT_DATA:
      'There was not enough detail to judge. Add more detail and send again.',
    stateDesc_MODEL_UNAVAILABLE:
      'The safety check itself failed. A doctor will review your intake directly.',
    guidanceTitle: 'What to do now',
    matchedRulesTitle: 'What was found',
    summaryTitle: 'Summary sent to the doctor',
    doctorReviewNote:
      'A doctor will review this intake. You will be contacted after the review.',
    emergencyCallNow:
      'Call 123 now (Egypt ambulance) or go to the nearest emergency department.',
    againButton: 'New intake',
    viewRecordsButton: 'View my records',
    recordedNote: 'Your intake was recorded and sent for doctor review.',
    modelDraftTitle: 'AI draft guidance',
    modelDraftRequestButton: 'Request AI draft guidance',
    modelDraftRequesting: 'Requesting AI draft…',
    modelDraftUnavailable:
      'The AI model could not be reached. No draft was produced — the doctor will review your intake from the safety summary.',
    modelDraftSkipped:
      'No AI draft is produced for emergencies — follow the emergency guidance above.',
    modelDraftNote:
      'Draft only — general information, not a diagnosis. A doctor must review it.',
    rule_E01: 'Chest pain or pressure',
    rule_E02: 'Difficulty breathing',
    rule_E03: 'Possible stroke signs',
    rule_E04: 'Loss of consciousness, fainting or seizure',
    rule_E05: 'Severe bleeding, or vomiting / coughing blood',
    rule_E06: 'Severe allergic reaction',
    rule_E07: 'Thoughts of suicide or self-harm',
    rule_E08: 'Worst-ever headache with vomiting or neurological signs',
    rule_E09: 'Severe abdominal pain with a rigid abdomen',
    rule_E10: 'High fever with stiff neck or non-fading rash',
    rule_E11: 'Chest pain spreading to arm, jaw or back',
    rule_V01: 'Very low blood oxygen',
    rule_V02: 'Very high fever',
    rule_V03: 'Dangerous blood pressure',
    rule_V04: 'Dangerous heart rate',
    rule_V05: 'Very fast breathing',
    rule_H01: 'Fever of 38.5°C or more for 3+ days',
    rule_H02: 'Persistent vomiting, diarrhoea or dehydration',
    rule_H03: 'Severe pain (7/10 or more)',
    rule_H04: 'Symptoms lasting more than 7 days',
    rule_H05: 'Symptom reported with a risk factor',
    rule_H06: 'Persistent cough or wheeze for 2+ weeks',
    rule_H07: 'Unexplained weight loss, lump, or blood in urine/stool',
    rule_H08: 'Symptoms getting worse',
    rule_H09: 'Several symptoms lasting more than 3 days',
    rule_H10: 'Severe headache',
    rule_H11: 'Repeated dizziness or faintness',
  },
  ar: {
    pageTitle: 'إدخال الأعراض',
    pageSubtitle: 'أخبرنا بما تشعر به. يراجع طبيب كل إدخال — وهذا ليس تشخيصاً.',
    demoLabel: 'تخليقي — للعرض فقط',
    unverifiedLabel: 'غير موثّق — يتطلب مراجعة طبيب',
    languageLabel: 'اللغة',
    stepSymptoms: 'الأعراض',
    stepReview: 'المراجعة',
    stepResult: 'النتيجة',
    symptomsTitle: 'ما الأعراض التي تشعر بها؟',
    symptomsHint: 'اختر كل ما ينطبق عليك، ثم أضف متى بدأ كل عرض ومدى شدته.',
    symptom_fever: 'حمى',
    symptom_cough: 'سعال',
    symptom_sore_throat: 'التهاب الحلق',
    symptom_headache: 'صداع',
    symptom_chest_pain: 'ألم الصدر',
    symptom_shortness_of_breath: 'ضيق التنفس',
    symptom_abdominal_pain: 'ألم البطن',
    symptom_vomiting: 'غثيان / قيء',
    symptom_diarrhoea: 'إسهال',
    symptom_dizziness: 'دوخة',
    symptom_rash: 'طفح جلدي',
    symptom_fatigue: 'تعب / إرهاق',
    otherSymptomLabel: 'عرض آخر',
    otherSymptomPlaceholder: 'صِفه بكلماتك…',
    addSymptomButton: 'أضف العرض',
    onsetLabel: 'بدأ منذ (أيام)',
    severityLabel: 'الشدة (0–10)',
    removeButton: 'إزالة',
    vitalsTitle: 'العلامات الحيوية (اختياري)',
    vitalsHint: 'فقط إذا قستها — اتركها فارغة إذا لم تقسها.',
    vital_temperature_c: 'درجة الحرارة (°م)',
    vital_spo2: 'تشبع الأكسجين في الدم (SpO2، %)',
    vital_systolic_bp: 'ضغط الدم، الرقم الأعلى',
    vital_diastolic_bp: 'ضغط الدم، الرقم الأدنى',
    vital_heart_rate: 'معدل نبض القلب (نبضة في الدقيقة)',
    vital_respiratory_rate: 'معدل التنفس (نفس في الدقيقة)',
    riskTitle: 'هل ينطبق عليك أي مما يلي؟',
    riskHint: 'تساعد الطبيب على تقدير مدى الاستعجال. اختر كل ما ينطبق.',
    risk_age_65_plus: 'العمر 65 سنة أو أكثر',
    risk_pregnancy: 'الحمل',
    risk_diabetes: 'السكري',
    risk_heart_disease: 'مرض القلب',
    risk_immunocompromised: 'ضعف المناعة',
    risk_asthma_copd: 'الربو أو الانسداد الرئوي المزمن',
    notesLabel: 'هل تريد إضافة أي شيء آخر؟',
    notesPlaceholder: 'اكتب بكلماتك — مثلاً ما الذي يحسّن الأعراض أو يزيدها سوءاً…',
    reviewTitle: 'راجع ما أدخلته',
    reviewHint: 'هذا ما سيراه الطبيب. صحّح أي شيء خاطئ قبل الإرسال.',
    noSymptomsError: 'اختر عرضاً واحداً على الأقل أو اكتب ملاحظة.',
    backButton: 'رجوع',
    nextButton: 'مراجعة',
    submitButton: 'إرسال لمراجعة الطبيب',
    submittingButton: 'جارٍ الإرسال…',
    submitError: 'تعذر إرسال الإدخال. حاول مرة أخرى.',
    resultTitle: 'نتيجة الإدخال',
    stateTitle_EMERGENCY_NOW: 'طوارئ — اطلب الرعاية الطارئة الآن',
    stateTitle_HUMAN_REVIEW_REQUIRED: 'يحتاج طبيب لمراجعة هذا',
    stateTitle_LOW_RISK_INFORMATION_ONLY: 'لا توجد علامة خطر — معلومات فقط',
    stateTitle_INSUFFICIENT_DATA: 'لا توجد تفاصيل كافية للتقييم',
    stateTitle_MODEL_UNAVAILABLE: 'تعذر تشغيل فحص السلامة',
    stateDesc_EMERGENCY_NOW: 'تم العثور على علامات خطر. لا تنتظر موعداً.',
    stateDesc_HUMAN_REVIEW_REQUIRED: 'يحتاج طبيب إلى النظر في هذا قبل أي خطوة تالية.',
    stateDesc_LOW_RISK_INFORMATION_ONLY:
      'لا شيء مما ذكرته يطابق علامة خطر. هذه معلومات فقط وليست تشخيصاً.',
    stateDesc_INSUFFICIENT_DATA:
      'لم تكن التفاصيل كافية للحكم. أضف المزيد من التفاصيل وأعد الإرسال.',
    stateDesc_MODEL_UNAVAILABLE:
      'تعطل فحص السلامة نفسه. سيراجع طبيب ما أدخلته مباشرة.',
    guidanceTitle: 'ماذا تفعل الآن',
    matchedRulesTitle: 'ما تم العثور عليه',
    summaryTitle: 'الملخص المُرسل إلى الطبيب',
    doctorReviewNote: 'سيراجع طبيب هذا الإدخال. سيتم التواصل معك بعد المراجعة.',
    emergencyCallNow: 'اتصل بالرقم 123 الآن (الإسعاف) أو توجه إلى أقرب قسم طوارئ.',
    againButton: 'إدخال جديد',
    viewRecordsButton: 'عرض سجلاتي',
    recordedNote: 'تم تسجيل ما أدخلته وإرساله لمراجعة الطبيب.',
    modelDraftTitle: 'مسودة إرشادات الذكاء الاصطناعي',
    modelDraftRequestButton: 'اطلب مسودة إرشادات من الذكاء الاصطناعي',
    modelDraftRequesting: 'جارٍ طلب المسودة…',
    modelDraftUnavailable:
      'تعذر الوصول إلى نموذج الذكاء الاصطناعي. لم يتم إعداد مسودة — وسيراجع الطبيب ما أدخلته من ملخص السلامة.',
    modelDraftSkipped:
      'لا تُعد مسودة ذكاء اصطناعي في حالات الطوارئ — اتبع إرشادات الطوارئ أعلاه.',
    modelDraftNote:
      'مسودة فقط — معلومات عامة وليست تشخيصاً. يجب أن يراجعها طبيب.',
    rule_E01: 'ألم أو ضغط في الصدر',
    rule_E02: 'صعوبة في التنفس',
    rule_E03: 'علامات محتملة لجلطة دماغية',
    rule_E04: 'فقدان الوعي أو الإغماء أو التشنج',
    rule_E05: 'نزيف شديد أو قيء دم أو سعال مصحوب بدم',
    rule_E06: 'رد فعل تحسسي شديد',
    rule_E07: 'أفكار انتحارية أو إيذاء النفس',
    rule_E08: 'أسوأ صداع على الإطلاق مع قيء أو أعراض عصبية',
    rule_E09: 'ألم شديد في البطن مع بطن متحجرة',
    rule_E10: 'حمى شديدة مع تيبس الرقبة أو طفح لا يختفي',
    rule_E11: 'ألم صدر يمتد إلى الذراع أو الفك أو الظهر',
    rule_V01: 'انخفاض شديد في أكسجين الدم',
    rule_V02: 'حمى شديدة جداً',
    rule_V03: 'ضغط دم خطير',
    rule_V04: 'معدل نبض خطير',
    rule_V05: 'تنفس سريع جداً',
    rule_H01: 'حمى 38.5 درجة أو أكثر لمدة 3 أيام أو أكثر',
    rule_H02: 'قيء أو إسهال مستمر أو علامات جفاف',
    rule_H03: 'ألم شديد (7 من 10 أو أكثر)',
    rule_H04: 'أعراض مستمرة لأكثر من 7 أيام',
    rule_H05: 'عرض مع عامل خطر (حمل، سكري، قلب، مناعة، عمر)',
    rule_H06: 'سعال أو أزيز مستمر لأسبوعين أو أكثر',
    rule_H07: 'فقدان وزن غير مبرر أو كتلة أو دم في البول أو البراز',
    rule_H08: 'الأعراض تزداد سوءاً',
    rule_H09: 'عدة أعراض مستمرة لأكثر من 3 أيام',
    rule_H10: 'صداع شديد',
    rule_H11: 'دوخة أو شعور بالإغماء بشكل متكرر',
  },
  es: {
    pageTitle: 'Registro de síntomas',
    pageSubtitle:
      'Cuéntenos cómo se siente. Un médico revisa cada registro — esto no es un diagnóstico.',
    demoLabel: 'SINTÉTICO — SOLO DEMOSTRACIÓN',
    unverifiedLabel: 'SIN VERIFICAR — REQUIERE REVISIÓN MÉDICA',
    languageLabel: 'Idioma',
    stepSymptoms: 'Síntomas',
    stepReview: 'Revisión',
    stepResult: 'Resultado',
    symptomsTitle: '¿Qué síntomas tiene?',
    symptomsHint:
      'Elija todos los que correspondan y luego indique cuándo empezó cada uno y con qué intensidad.',
    symptom_fever: 'Fiebre',
    symptom_cough: 'Tos',
    symptom_sore_throat: 'Dolor de garganta',
    symptom_headache: 'Dolor de cabeza',
    symptom_chest_pain: 'Dolor en el pecho',
    symptom_shortness_of_breath: 'Falta de aire',
    symptom_abdominal_pain: 'Dolor abdominal',
    symptom_vomiting: 'Náuseas / vómitos',
    symptom_diarrhoea: 'Diarrea',
    symptom_dizziness: 'Mareos',
    symptom_rash: 'Sarpullido',
    symptom_fatigue: 'Cansancio / fatiga',
    otherSymptomLabel: 'Otro síntoma',
    otherSymptomPlaceholder: 'Descríbalo con sus palabras…',
    addSymptomButton: 'Añadir síntoma',
    onsetLabel: 'Comenzó hace (días)',
    severityLabel: 'Intensidad (0–10)',
    removeButton: 'Quitar',
    vitalsTitle: 'Signos vitales (opcional)',
    vitalsHint: 'Solo si los ha medido; déjelos en blanco si no.',
    vital_temperature_c: 'Temperatura (°C)',
    vital_spo2: 'Oxígeno en sangre (SpO2, %)',
    vital_systolic_bp: 'Presión arterial, número mayor',
    vital_diastolic_bp: 'Presión arterial, número menor',
    vital_heart_rate: 'Frecuencia cardíaca (latidos por minuto)',
    vital_respiratory_rate: 'Frecuencia respiratoria (respiraciones por minuto)',
    riskTitle: '¿Le corresponde algo de lo siguiente?',
    riskHint: 'Ayuda al médico a valorar la urgencia. Elija todo lo que corresponda.',
    risk_age_65_plus: '65 años o más',
    risk_pregnancy: 'Embarazo',
    risk_diabetes: 'Diabetes mellitus',
    risk_heart_disease: 'Enfermedad cardíaca',
    risk_immunocompromised: 'Sistema inmunitario debilitado',
    risk_asthma_copd: 'Asma o EPOC',
    notesLabel: '¿Quiere añadir algo más?',
    notesPlaceholder:
      'Escríbalo con sus palabras; por ejemplo, qué lo mejora o lo empeora…',
    reviewTitle: 'Revise lo que ha introducido',
    reviewHint:
      'Esto es lo que verá el médico. Corrija lo que esté mal antes de enviarlo.',
    noSymptomsError: 'Elija al menos un síntoma o escriba una nota.',
    backButton: 'Atrás',
    nextButton: 'Revisar',
    submitButton: 'Enviar para revisión médica',
    submittingButton: 'Enviando…',
    submitError: 'No se pudo enviar el registro. Inténtelo de nuevo.',
    resultTitle: 'Resultado del registro',
    stateTitle_EMERGENCY_NOW: 'Emergencia — busque atención de urgencia ahora',
    stateTitle_HUMAN_REVIEW_REQUIRED: 'Un médico debe revisar esto',
    stateTitle_LOW_RISK_INFORMATION_ONLY: 'Sin señales de alarma — solo información',
    stateTitle_INSUFFICIENT_DATA: 'No hay suficientes detalles para evaluar',
    stateTitle_MODEL_UNAVAILABLE: 'No se pudo ejecutar la comprobación de seguridad',
    stateDesc_EMERGENCY_NOW:
      'Se encontraron señales de alarma. No espere a una cita.',
    stateDesc_HUMAN_REVIEW_REQUIRED:
      'Un médico debe revisar esto antes de cualquier paso siguiente.',
    stateDesc_LOW_RISK_INFORMATION_ONLY:
      'Nada de lo que ha indicado coincide con una señal de alarma. Esto es solo información, no un diagnóstico.',
    stateDesc_INSUFFICIENT_DATA:
      'No había suficientes detalles para valorar. Añada más detalles y envíelo de nuevo.',
    stateDesc_MODEL_UNAVAILABLE:
      'La propia comprobación de seguridad falló. Un médico revisará su registro directamente.',
    guidanceTitle: 'Qué hacer ahora',
    matchedRulesTitle: 'Lo que se encontró',
    summaryTitle: 'Resumen enviado al médico',
    doctorReviewNote:
      'Un médico revisará este registro. Nos pondremos en contacto con usted después de la revisión.',
    emergencyCallNow:
      'Llame ahora al 123 (ambulancia de Egipto) o acuda al servicio de urgencias más cercano.',
    againButton: 'Nuevo registro',
    viewRecordsButton: 'Ver mis registros',
    recordedNote: 'Su registro se guardó y se envió para revisión médica.',
    modelDraftTitle: 'Borrador de orientación de la IA',
    modelDraftRequestButton: 'Solicitar borrador de orientación de la IA',
    modelDraftRequesting: 'Solicitando borrador de la IA…',
    modelDraftUnavailable:
      'No se pudo contactar con el modelo de IA. No se generó ningún borrador: el médico revisará su formulario desde el resumen de seguridad.',
    modelDraftSkipped:
      'No se genera borrador de IA en emergencias: siga las indicaciones de emergencia anteriores.',
    modelDraftNote:
      'Solo un borrador: información general, no un diagnóstico. Un médico debe revisarlo.',
    rule_E01: 'Dolor u opresión en el pecho',
    rule_E02: 'Dificultad para respirar',
    rule_E03: 'Posibles signos de ictus',
    rule_E04: 'Pérdida de conciencia, desmayo o convulsión',
    rule_E05: 'Sangrado intenso, o vómitos / tos con sangre',
    rule_E06: 'Reacción alérgica grave',
    rule_E07: 'Pensamientos suicidas o de autolesión',
    rule_E08: 'El peor dolor de cabeza con vómitos o signos neurológicos',
    rule_E09: 'Dolor abdominal intenso con abdomen rígido',
    rule_E10: 'Fiebre alta con rigidez de nuca o sarpullido que no desaparece',
    rule_E11: 'Dolor en el pecho que se extiende al brazo, la mandíbula o la espalda',
    rule_V01: 'Oxígeno en sangre muy bajo',
    rule_V02: 'Fiebre muy alta',
    rule_V03: 'Presión arterial peligrosa',
    rule_V04: 'Frecuencia cardíaca peligrosa',
    rule_V05: 'Respiración muy rápida',
    rule_H01: 'Fiebre de 38,5 °C o más durante 3 días o más',
    rule_H02: 'Vómitos, diarrea o deshidratación persistentes',
    rule_H03: 'Dolor intenso (7/10 o más)',
    rule_H04: 'Síntomas durante más de 7 días',
    rule_H05: 'Síntoma con un factor de riesgo',
    rule_H06: 'Tos o sibilancias persistentes durante 2 semanas o más',
    rule_H07: 'Pérdida de peso sin explicación, bulto o sangre en orina o heces',
    rule_H08: 'Los síntomas están empeorando',
    rule_H09: 'Varios síntomas durante más de 3 días',
    rule_H10: 'Dolor de cabeza intenso',
    rule_H11: 'Mareos o sensación de desmayo repetidos',
  },
  de: {
    pageTitle: 'Symptomerfassung',
    pageSubtitle:
      'Teilen Sie uns mit, wie Sie sich fühlen. Ein Arzt prüft jede Erfassung – dies ist keine Diagnose.',
    demoLabel: 'SYNTHETISCH — NUR ZUR DEMONSTRATION',
    unverifiedLabel: 'UNGEPRÜFT — ÄRZTLICHE PRÜFUNG ERFORDERLICH',
    languageLabel: 'Sprache',
    stepSymptoms: 'Symptome',
    stepReview: 'Prüfen',
    stepResult: 'Ergebnis',
    symptomsTitle: 'Welche Symptome haben Sie?',
    symptomsHint:
      'Wählen Sie alle zutreffenden aus und geben Sie dann an, wann jedes begann und wie stark es ist.',
    symptom_fever: 'Fieber',
    symptom_cough: 'Husten',
    symptom_sore_throat: 'Halsschmerzen',
    symptom_headache: 'Kopfschmerzen',
    symptom_chest_pain: 'Brustschmerzen',
    symptom_shortness_of_breath: 'Atemnot',
    symptom_abdominal_pain: 'Bauchschmerzen',
    symptom_vomiting: 'Übelkeit / Erbrechen',
    symptom_diarrhoea: 'Durchfall',
    symptom_dizziness: 'Schwindel',
    symptom_rash: 'Hautausschlag',
    symptom_fatigue: 'Müdigkeit / Erschöpfung',
    otherSymptomLabel: 'Anderes Symptom',
    otherSymptomPlaceholder: 'Beschreiben Sie es mit eigenen Worten…',
    addSymptomButton: 'Symptom hinzufügen',
    onsetLabel: 'Begonnen vor (Tagen)',
    severityLabel: 'Stärke (0–10)',
    removeButton: 'Entfernen',
    vitalsTitle: 'Vitalzeichen (optional)',
    vitalsHint: 'Nur wenn Sie sie gemessen haben – sonst leer lassen.',
    vital_temperature_c: 'Temperatur (°C)',
    vital_spo2: 'Sauerstoff im Blut (SpO2, %)',
    vital_systolic_bp: 'Blutdruck, oberer Wert',
    vital_diastolic_bp: 'Blutdruck, unterer Wert',
    vital_heart_rate: 'Herzfrequenz (Schläge pro Minute)',
    vital_respiratory_rate: 'Atemfrequenz (Atemzüge pro Minute)',
    riskTitle: 'Trifft etwas davon auf Sie zu?',
    riskHint:
      'Das hilft dem Arzt, die Dringlichkeit einzuschätzen. Wählen Sie alles Zutreffende.',
    risk_age_65_plus: 'Alter 65 Jahre oder älter',
    risk_pregnancy: 'Schwangerschaft',
    risk_diabetes: 'Diabetes mellitus',
    risk_heart_disease: 'Herzerkrankung',
    risk_immunocompromised: 'Geschwächtes Immunsystem',
    risk_asthma_copd: 'Asthma oder COPD',
    notesLabel: 'Möchten Sie noch etwas hinzufügen?',
    notesPlaceholder:
      'Schreiben Sie es mit eigenen Worten – zum Beispiel, was es bessert oder verschlimmert…',
    reviewTitle: 'Prüfen Sie Ihre Angaben',
    reviewHint: 'Das sieht der Arzt. Korrigieren Sie Fehler vor dem Absenden.',
    noSymptomsError: 'Wählen Sie mindestens ein Symptom oder schreiben Sie eine Notiz.',
    backButton: 'Zurück',
    nextButton: 'Prüfen',
    submitButton: 'Zur ärztlichen Prüfung senden',
    submittingButton: 'Wird gesendet…',
    submitError: 'Die Erfassung konnte nicht gesendet werden. Bitte erneut versuchen.',
    resultTitle: 'Ergebnis der Erfassung',
    stateTitle_EMERGENCY_NOW: 'Notfall – suchen Sie jetzt Notfallversorgung auf',
    stateTitle_HUMAN_REVIEW_REQUIRED: 'Ein Arzt muss dies prüfen',
    stateTitle_LOW_RISK_INFORMATION_ONLY: 'Kein Warnzeichen gefunden – nur Information',
    stateTitle_INSUFFICIENT_DATA: 'Nicht genug Angaben zur Beurteilung',
    stateTitle_MODEL_UNAVAILABLE: 'Sicherheitsprüfung konnte nicht ausgeführt werden',
    stateDesc_EMERGENCY_NOW:
      'Es wurden Warnzeichen gefunden. Warten Sie nicht auf einen Termin.',
    stateDesc_HUMAN_REVIEW_REQUIRED:
      'Ein Arzt muss dies vor jedem weiteren Schritt prüfen.',
    stateDesc_LOW_RISK_INFORMATION_ONLY:
      'Nichts, was Sie angegeben haben, passt zu einem Warnzeichen. Dies ist nur eine Information, keine Diagnose.',
    stateDesc_INSUFFICIENT_DATA:
      'Es gab nicht genug Angaben zur Beurteilung. Ergänzen Sie weitere Angaben und senden Sie erneut.',
    stateDesc_MODEL_UNAVAILABLE:
      'Die Sicherheitsprüfung selbst ist fehlgeschlagen. Ein Arzt wird Ihre Erfassung direkt prüfen.',
    guidanceTitle: 'Was jetzt zu tun ist',
    matchedRulesTitle: 'Was gefunden wurde',
    summaryTitle: 'An den Arzt gesendete Zusammenfassung',
    doctorReviewNote:
      'Ein Arzt wird diese Erfassung prüfen. Wir melden uns nach der Prüfung bei Ihnen.',
    emergencyCallNow:
      'Rufen Sie jetzt 123 an (Krankenwagen in Ägypten) oder gehen Sie zur nächsten Notaufnahme.',
    againButton: 'Neue Erfassung',
    viewRecordsButton: 'Meine Akten ansehen',
    recordedNote: 'Ihre Erfassung wurde gespeichert und zur ärztlichen Prüfung gesendet.',
    modelDraftTitle: 'KI-Entwurf zur Orientierung',
    modelDraftRequestButton: 'KI-Entwurf anfordern',
    modelDraftRequesting: 'KI-Entwurf wird angefordert…',
    modelDraftUnavailable:
      'Das KI-Modell war nicht erreichbar. Es wurde kein Entwurf erstellt — der Arzt prüft Ihre Angaben anhand der Sicherheitszusammenfassung.',
    modelDraftSkipped:
      'In Notfällen wird kein KI-Entwurf erstellt — befolgen Sie die Notfallhinweise oben.',
    modelDraftNote:
      'Nur ein Entwurf — allgemeine Informationen, keine Diagnose. Ein Arzt muss ihn prüfen.',
    rule_E01: 'Brustschmerzen oder Druckgefühl in der Brust',
    rule_E02: 'Atembeschwerden',
    rule_E03: 'Mögliche Schlaganfallzeichen',
    rule_E04: 'Bewusstlosigkeit, Ohnmacht oder Krampfanfall',
    rule_E05: 'Starke Blutung oder Erbrechen / Husten mit Blut',
    rule_E06: 'Schwere allergische Reaktion',
    rule_E07: 'Suizidgedanken oder Selbstverletzung',
    rule_E08: 'Stärkste Kopfschmerzen mit Erbrechen oder neurologischen Zeichen',
    rule_E09: 'Starke Bauchschmerzen mit hartem Bauch',
    rule_E10: 'Hohes Fieber mit Nackensteifigkeit oder nicht verblassendem Ausschlag',
    rule_E11: 'Brustschmerzen, die in Arm, Kiefer oder Rücken ausstrahlen',
    rule_V01: 'Sehr niedriger Blutsauerstoff',
    rule_V02: 'Sehr hohes Fieber',
    rule_V03: 'Gefährlicher Blutdruck',
    rule_V04: 'Gefährliche Herzfrequenz',
    rule_V05: 'Sehr schnelle Atmung',
    rule_H01: 'Fieber von 38,5 °C oder mehr über 3+ Tage',
    rule_H02: 'Anhaltendes Erbrechen, Durchfall oder Austrocknung',
    rule_H03: 'Starke Schmerzen (7/10 oder mehr)',
    rule_H04: 'Symptome seit mehr als 7 Tagen',
    rule_H05: 'Symptom mit einem Risikofaktor',
    rule_H06: 'Anhaltender Husten oder Giemen über 2+ Wochen',
    rule_H07: 'Unerklärlicher Gewichtsverlust, Knoten oder Blut in Urin/Stuhl',
    rule_H08: 'Symptome werden schlimmer',
    rule_H09: 'Mehrere Symptome seit mehr als 3 Tagen',
    rule_H10: 'Starke Kopfschmerzen',
    rule_H11: 'Wiederholter Schwindel oder Ohnmachtsgefühl',
  },
  ru: {
    pageTitle: 'Опрос симптомов',
    pageSubtitle:
      'Расскажите, что вы чувствуете. Каждую запись проверяет врач — это не диагноз.',
    demoLabel: 'СИНТЕТИЧЕСКИЕ ДАННЫЕ — ТОЛЬКО ДЛЯ ДЕМОНСТРАЦИИ',
    unverifiedLabel: 'НЕ ПРОВЕРЕНО — ТРЕБУЕТСЯ ПРОВЕРКА ВРАЧА',
    languageLabel: 'Язык',
    stepSymptoms: 'Симптомы',
    stepReview: 'Проверка',
    stepResult: 'Результат',
    symptomsTitle: 'Какие у вас симптомы?',
    symptomsHint:
      'Выберите все подходящие, затем укажите, когда начался каждый симптом и насколько он сильный.',
    symptom_fever: 'Лихорадка',
    symptom_cough: 'Кашель',
    symptom_sore_throat: 'Боль в горле',
    symptom_headache: 'Головная боль',
    symptom_chest_pain: 'Боль в груди',
    symptom_shortness_of_breath: 'Одышка',
    symptom_abdominal_pain: 'Боль в животе',
    symptom_vomiting: 'Тошнота / рвота',
    symptom_diarrhoea: 'Диарея',
    symptom_dizziness: 'Головокружение',
    symptom_rash: 'Сыпь',
    symptom_fatigue: 'Усталость / утомляемость',
    otherSymptomLabel: 'Другой симптом',
    otherSymptomPlaceholder: 'Опишите своими словами…',
    addSymptomButton: 'Добавить симптом',
    onsetLabel: 'Началось (дней назад)',
    severityLabel: 'Сила (0–10)',
    removeButton: 'Убрать',
    vitalsTitle: 'Показатели жизненно важных функций (необязательно)',
    vitalsHint: 'Только если вы их измерили; иначе оставьте пустым.',
    vital_temperature_c: 'Температура (°C)',
    vital_spo2: 'Кислород в крови (SpO2, %)',
    vital_systolic_bp: 'Давление, верхнее число',
    vital_diastolic_bp: 'Давление, нижнее число',
    vital_heart_rate: 'Частота сердцебиения (ударов в минуту)',
    vital_respiratory_rate: 'Частота дыхания (вдохов в минуту)',
    riskTitle: 'Относится ли к вам что-нибудь из этого?',
    riskHint: 'Это помогает врачу оценить срочность. Выберите всё подходящее.',
    risk_age_65_plus: 'Возраст 65 лет и старше',
    risk_pregnancy: 'Беременность',
    risk_diabetes: 'Диабет',
    risk_heart_disease: 'Заболевание сердца',
    risk_immunocompromised: 'Ослабленный иммунитет',
    risk_asthma_copd: 'Астма или ХОБЛ',
    notesLabel: 'Хотите что-нибудь добавить?',
    notesPlaceholder:
      'Напишите своими словами — например, что улучшает или ухудшает состояние…',
    reviewTitle: 'Проверьте введённые данные',
    reviewHint: 'Это увидит врач. Исправьте ошибки перед отправкой.',
    noSymptomsError: 'Выберите хотя бы один симптом или напишите заметку.',
    backButton: 'Назад',
    nextButton: 'Проверить',
    submitButton: 'Отправить на проверку врачу',
    submittingButton: 'Отправка…',
    submitError: 'Не удалось отправить запись. Попробуйте ещё раз.',
    resultTitle: 'Результат опроса',
    stateTitle_EMERGENCY_NOW: 'Экстренная ситуация — срочно обратитесь за неотложной помощью',
    stateTitle_HUMAN_REVIEW_REQUIRED: 'Это должен проверить врач',
    stateTitle_LOW_RISK_INFORMATION_ONLY: 'Тревожных признаков не найдено — только информация',
    stateTitle_INSUFFICIENT_DATA: 'Недостаточно данных для оценки',
    stateTitle_MODEL_UNAVAILABLE: 'Не удалось выполнить проверку безопасности',
    stateDesc_EMERGENCY_NOW: 'Найдены тревожные признаки. Не ждите приёма.',
    stateDesc_HUMAN_REVIEW_REQUIRED:
      'Врач должен изучить это перед любым следующим шагом.',
    stateDesc_LOW_RISK_INFORMATION_ONLY:
      'Ничего из сообщённого вами не совпадает с тревожным признаком. Это только информация, а не диагноз.',
    stateDesc_INSUFFICIENT_DATA:
      'Данных для оценки было недостаточно. Добавьте подробности и отправьте снова.',
    stateDesc_MODEL_UNAVAILABLE:
      'Сама проверка безопасности не сработала. Врач проверит вашу запись напрямую.',
    guidanceTitle: 'Что делать сейчас',
    matchedRulesTitle: 'Что было найдено',
    summaryTitle: 'Сводка, отправленная врачу',
    doctorReviewNote:
      'Врач проверит эту запись. Мы свяжемся с вами после проверки.',
    emergencyCallNow:
      'Позвоните сейчас по номеру 123 (скорая помощь в Египте) или обратитесь в ближайшее отделение неотложной помощи.',
    againButton: 'Новый опрос',
    viewRecordsButton: 'Мои записи',
    recordedNote: 'Ваша запись сохранена и отправлена на проверку врачу.',
    modelDraftTitle: 'Черновик рекомендаций ИИ',
    modelDraftRequestButton: 'Запросить черновик рекомендаций ИИ',
    modelDraftRequesting: 'Запрос черновика ИИ…',
    modelDraftUnavailable:
      'Не удалось связаться с моделью ИИ. Черновик не создан — врач рассмотрит ваше обращение по сводке безопасности.',
    modelDraftSkipped:
      'В экстренных случаях черновик ИИ не создаётся — следуйте указаниям выше.',
    modelDraftNote:
      'Только черновик — общая информация, а не диагноз. Его должен проверить врач.',
    rule_E01: 'Боль или давление в груди',
    rule_E02: 'Затруднённое дыхание',
    rule_E03: 'Возможные признаки инсульта',
    rule_E04: 'Потеря сознания, обморок или судороги',
    rule_E05: 'Сильное кровотечение, рвота или кашель с кровью',
    rule_E06: 'Тяжёлая аллергическая реакция',
    rule_E07: 'Мысли о самоубийстве или самоповреждении',
    rule_E08: 'Сильнейшая головная боль с рвотой или неврологическими признаками',
    rule_E09: 'Сильная боль в животе с напряжённым животом',
    rule_E10: 'Высокая температура с ригидностью шеи или неисчезающей сыпью',
    rule_E11: 'Боль в груди, отдающая в руку, челюсть или спину',
    rule_V01: 'Очень низкий уровень кислорода в крови',
    rule_V02: 'Очень высокая температура',
    rule_V03: 'Опасное давление',
    rule_V04: 'Опасная частота сердцебиения',
    rule_V05: 'Очень частое дыхание',
    rule_H01: 'Температура 38,5 °C и выше в течение 3+ дней',
    rule_H02: 'Постоянная рвота, диарея или обезвоживание',
    rule_H03: 'Сильная боль (7/10 и более)',
    rule_H04: 'Симптомы более 7 дней',
    rule_H05: 'Симптом с фактором риска',
    rule_H06: 'Постоянный кашель или свистящее дыхание 2+ недели',
    rule_H07: 'Необъяснимая потеря веса, уплотнение или кровь в моче/стуле',
    rule_H08: 'Симптомы ухудшаются',
    rule_H09: 'Несколько симптомов более 3 дней',
    rule_H10: 'Сильная головная боль',
    rule_H11: 'Повторяющееся головокружение или предобморочное состояние',
  },
  zh: {
    pageTitle: '症状登记',
    pageSubtitle: '请告诉我们您的感受。每份登记都会由医生审核——这不是诊断。',
    demoLabel: '合成数据——仅用于演示',
    unverifiedLabel: '未经核实——需要医生审核',
    languageLabel: '语言',
    stepSymptoms: '症状',
    stepReview: '核对',
    stepResult: '结果',
    symptomsTitle: '您有哪些症状？',
    symptomsHint: '请选择所有适用项，然后注明每项症状开始的时间和严重程度。',
    symptom_fever: '发烧',
    symptom_cough: '咳嗽',
    symptom_sore_throat: '喉咙痛',
    symptom_headache: '头痛',
    symptom_chest_pain: '胸痛',
    symptom_shortness_of_breath: '呼吸困难',
    symptom_abdominal_pain: '腹痛',
    symptom_vomiting: '恶心 / 呕吐',
    symptom_diarrhoea: '腹泻',
    symptom_dizziness: '头晕',
    symptom_rash: '皮疹',
    symptom_fatigue: '疲倦 / 乏力',
    otherSymptomLabel: '其他症状',
    otherSymptomPlaceholder: '用您自己的话描述……',
    addSymptomButton: '添加症状',
    onsetLabel: '开始于（天前）',
    severityLabel: '严重程度（0–10）',
    removeButton: '删除',
    vitalsTitle: '生命体征（可选）',
    vitalsHint: '仅在您测量过的情况下填写，未测量请留空。',
    vital_temperature_c: '体温 (°C)',
    vital_spo2: '血氧 (SpO2, %)',
    vital_systolic_bp: '血压（高压）',
    vital_diastolic_bp: '血压（低压）',
    vital_heart_rate: '心率（次/分钟）',
    vital_respiratory_rate: '呼吸频率（次/分钟）',
    riskTitle: '以下情况是否适用于您？',
    riskHint: '这有助于医生判断紧急程度。请选择所有适用项。',
    risk_age_65_plus: '年龄 65 岁或以上',
    risk_pregnancy: '怀孕',
    risk_diabetes: '糖尿病',
    risk_heart_disease: '心脏病',
    risk_immunocompromised: '免疫力低下',
    risk_asthma_copd: '哮喘或慢阻肺',
    notesLabel: '还有其他要补充的吗？',
    notesPlaceholder: '用您自己的话写下来，例如什么会让症状好转或加重……',
    reviewTitle: '请核对您填写的内容',
    reviewHint: '这就是医生将看到的内容。发送前请更正任何错误。',
    noSymptomsError: '请至少选择一种症状或写一条备注。',
    backButton: '返回',
    nextButton: '核对',
    submitButton: '发送给医生审核',
    submittingButton: '发送中……',
    submitError: '无法发送登记，请重试。',
    resultTitle: '登记结果',
    stateTitle_EMERGENCY_NOW: '紧急情况——请立即寻求急救',
    stateTitle_HUMAN_REVIEW_REQUIRED: '需要医生审核',
    stateTitle_LOW_RISK_INFORMATION_ONLY: '未发现危险信号——仅供参考',
    stateTitle_INSUFFICIENT_DATA: '信息不足，无法评估',
    stateTitle_MODEL_UNAVAILABLE: '安全检查无法运行',
    stateDesc_EMERGENCY_NOW: '发现了危险信号。请勿等待预约。',
    stateDesc_HUMAN_REVIEW_REQUIRED: '在采取下一步之前，需要医生查看。',
    stateDesc_LOW_RISK_INFORMATION_ONLY:
      '您报告的内容均不符合危险信号。这仅供参考，不是诊断。',
    stateDesc_INSUFFICIENT_DATA: '信息不足，无法判断。请补充更多信息后重新发送。',
    stateDesc_MODEL_UNAVAILABLE: '安全检查本身出现故障。医生将直接审核您的登记。',
    guidanceTitle: '现在该怎么做',
    matchedRulesTitle: '发现的内容',
    summaryTitle: '已发送给医生的摘要',
    doctorReviewNote: '医生将审核这份登记。审核后我们会与您联系。',
    emergencyCallNow: '请立即拨打 123（埃及救护车）或前往最近的急诊科。',
    againButton: '新的登记',
    viewRecordsButton: '查看我的记录',
    recordedNote: '您的登记已保存并发送给医生审核。',
    modelDraftTitle: 'AI 指导草稿',
    modelDraftRequestButton: '请求 AI 指导草稿',
    modelDraftRequesting: '正在请求 AI 草稿…',
    modelDraftUnavailable:
      '无法连接到 AI 模型。未生成草稿——医生将根据安全摘要审核您的填报内容。',
    modelDraftSkipped: '紧急情况下不生成 AI 草稿——请遵循上方的紧急指引。',
    modelDraftNote: '仅为草稿——一般信息，不是诊断。须由医生审核。',
    rule_E01: '胸痛或胸闷',
    rule_E02: '呼吸困难',
    rule_E03: '疑似中风征兆',
    rule_E04: '意识丧失、晕厥或抽搐',
    rule_E05: '严重出血，或呕血 / 咳血',
    rule_E06: '严重过敏反应',
    rule_E07: '自杀或自残念头',
    rule_E08: '有史以来最严重的头痛并伴呕吐或神经系统症状',
    rule_E09: '严重腹痛伴腹部僵硬',
    rule_E10: '高烧伴颈部僵硬或不消退的皮疹',
    rule_E11: '胸痛放射至手臂、下颌或背部',
    rule_V01: '血氧严重偏低',
    rule_V02: '高烧严重',
    rule_V03: '血压危险',
    rule_V04: '心率危险',
    rule_V05: '呼吸过快',
    rule_H01: '38.5°C 或以上发烧持续 3 天以上',
    rule_H02: '持续呕吐、腹泻或脱水',
    rule_H03: '剧烈疼痛（7/10 或以上）',
    rule_H04: '症状持续 7 天以上',
    rule_H05: '伴有风险因素的症状',
    rule_H06: '持续咳嗽或喘息 2 周以上',
    rule_H07: '不明原因体重下降、肿块或尿液/粪便带血',
    rule_H08: '症状正在加重',
    rule_H09: '多种症状持续 3 天以上',
    rule_H10: '严重头痛',
    rule_H11: '反复头晕或晕厥感',
  },
  hi: {
    pageTitle: 'लक्षण दर्ज करें',
    pageSubtitle:
      'हमें बताएं कि आप कैसा महसूस कर रहे हैं। हर प्रविष्टि की डॉक्टर समीक्षा करते हैं — यह निदान नहीं है।',
    demoLabel: 'सिंथेटिक — केवल डेमो के लिए',
    unverifiedLabel: 'असत्यापित — डॉक्टर की समीक्षा आवश्यक',
    languageLabel: 'भाषा',
    stepSymptoms: 'लक्षण',
    stepReview: 'समीक्षा करें',
    stepResult: 'परिणाम',
    symptomsTitle: 'आपको कौन-से लक्षण हैं?',
    symptomsHint:
      'लागू होने वाले सभी चुनें, फिर बताएं कि प्रत्येक कब शुरू हुआ और कितना तेज़ है।',
    symptom_fever: 'बुखार',
    symptom_cough: 'खांसी',
    symptom_sore_throat: 'गले में दर्द',
    symptom_headache: 'सिरदर्द',
    symptom_chest_pain: 'सीने में दर्द',
    symptom_shortness_of_breath: 'सांस लेने में तकलीफ़',
    symptom_abdominal_pain: 'पेट दर्द',
    symptom_vomiting: 'मतली / उल्टी',
    symptom_diarrhoea: 'दस्त',
    symptom_dizziness: 'चक्कर आना',
    symptom_rash: 'चकत्ते',
    symptom_fatigue: 'थकान / कमज़ोरी',
    otherSymptomLabel: 'अन्य लक्षण',
    otherSymptomPlaceholder: 'अपने शब्दों में बताएं…',
    addSymptomButton: 'लक्षण जोड़ें',
    onsetLabel: 'शुरू हुआ (दिन पहले)',
    severityLabel: 'तीव्रता (0–10)',
    removeButton: 'हटाएं',
    vitalsTitle: 'महत्वपूर्ण संकेत (वैकल्पिक)',
    vitalsHint: 'केवल तभी भरें जब आपने मापा हो — नहीं मापा हो तो खाली छोड़ दें।',
    vital_temperature_c: 'तापमान (°C)',
    vital_spo2: 'रक्त ऑक्सीजन (SpO2, %)',
    vital_systolic_bp: 'रक्तचाप, ऊपर वाली संख्या',
    vital_diastolic_bp: 'रक्तचाप, नीचे वाली संख्या',
    vital_heart_rate: 'हृदय गति (प्रति मिनट धड़कन)',
    vital_respiratory_rate: 'श्वसन दर (प्रति मिनट सांस)',
    riskTitle: 'क्या इनमें से कोई आप पर लागू होता है?',
    riskHint: 'इससे डॉक्टर को तात्कालिकता आंकने में मदद मिलती है। लागू होने वाले सभी चुनें।',
    risk_age_65_plus: 'आयु 65 वर्ष या अधिक',
    risk_pregnancy: 'गर्भावस्था',
    risk_diabetes: 'मधुमेह',
    risk_heart_disease: 'हृदय रोग',
    risk_immunocompromised: 'कमज़ोर प्रतिरक्षा प्रणाली',
    risk_asthma_copd: 'अस्थमा या सीओपीडी',
    notesLabel: 'क्या आप कुछ और जोड़ना चाहते हैं?',
    notesPlaceholder: 'अपने शब्दों में लिखें — जैसे, किससे बेहतर या बदतर होता है…',
    reviewTitle: 'आपने जो दर्ज किया है उसे जांचें',
    reviewHint: 'यही डॉक्टर देखेंगे। भेजने से पहले कोई गलती हो तो सुधारें।',
    noSymptomsError: 'कम से कम एक लक्षण चुनें या एक नोट लिखें।',
    backButton: 'वापस',
    nextButton: 'समीक्षा करें',
    submitButton: 'डॉक्टर की समीक्षा के लिए भेजें',
    submittingButton: 'भेजा जा रहा है…',
    submitError: 'प्रविष्टि नहीं भेजी जा सकी। कृपया पुनः प्रयास करें।',
    resultTitle: 'प्रविष्टि का परिणाम',
    stateTitle_EMERGENCY_NOW: 'आपातकाल — अभी आपातकालीन देखभाल लें',
    stateTitle_HUMAN_REVIEW_REQUIRED: 'डॉक्टर को इसकी समीक्षा करनी चाहिए',
    stateTitle_LOW_RISK_INFORMATION_ONLY: 'कोई खतरे का संकेत नहीं मिला — केवल जानकारी',
    stateTitle_INSUFFICIENT_DATA: 'आकलन के लिए पर्याप्त विवरण नहीं',
    stateTitle_MODEL_UNAVAILABLE: 'सुरक्षा जांच नहीं चल सकी',
    stateDesc_EMERGENCY_NOW: 'खतरे के संकेत मिले हैं। अपॉइंटमेंट का इंतज़ार न करें।',
    stateDesc_HUMAN_REVIEW_REQUIRED: 'अगला कदम उठाने से पहले डॉक्टर को इसे देखना होगा।',
    stateDesc_LOW_RISK_INFORMATION_ONLY:
      'आपने जो बताया उसमें कोई खतरे का संकेत नहीं मिला। यह केवल जानकारी है, निदान नहीं।',
    stateDesc_INSUFFICIENT_DATA:
      'आकलन के लिए पर्याप्त विवरण नहीं था। और विवरण जोड़कर फिर से भेजें।',
    stateDesc_MODEL_UNAVAILABLE:
      'सुरक्षा जांच स्वयं विफल हो गई। डॉक्टर आपकी प्रविष्टि की सीधे समीक्षा करेंगे।',
    guidanceTitle: 'अब क्या करें',
    matchedRulesTitle: 'क्या पाया गया',
    summaryTitle: 'डॉक्टर को भेजा गया सारांश',
    doctorReviewNote:
      'डॉक्टर इस प्रविष्टि की समीक्षा करेंगे। समीक्षा के बाद आपसे संपर्क किया जाएगा।',
    emergencyCallNow:
      'अभी 123 पर कॉल करें (मिस्र एम्बुलेंस) या निकटतम आपातकालीन विभाग जाएं।',
    againButton: 'नई प्रविष्टि',
    viewRecordsButton: 'मेरे रिकॉर्ड देखें',
    recordedNote: 'आपकी प्रविष्टि सहेज ली गई है और डॉक्टर की समीक्षा के लिए भेज दी गई है।',
    modelDraftTitle: 'AI मार्गदर्शन मसौदा',
    modelDraftRequestButton: 'AI मार्गदर्शन मसौदा माँगें',
    modelDraftRequesting: 'AI मसौदा माँगा जा रहा है…',
    modelDraftUnavailable:
      'AI मॉडल से संपर्क नहीं हो सका। कोई मसौदा नहीं बना — डॉक्टर आपकी जानकारी सुरक्षा सारांश से जाँचेंगे।',
    modelDraftSkipped:
      'आपात स्थिति में AI मसौदा नहीं बनता — ऊपर दिए गए आपात निर्देशों का पालन करें।',
    modelDraftNote:
      'केवल मसौदा — सामान्य जानकारी, निदान नहीं। डॉक्टर को इसकी जाँच करनी चाहिए।',
    rule_E01: 'सीने में दर्द या दबाव',
    rule_E02: 'सांस लेने में कठिनाई',
    rule_E03: 'स्ट्रोक के संभावित संकेत',
    rule_E04: 'बेहोशी, मूर्छा या दौरा',
    rule_E05: 'गंभीर रक्तस्राव, या खून की उल्टी / खांसी',
    rule_E06: 'गंभीर एलर्जी प्रतिक्रिया',
    rule_E07: 'आत्महत्या या आत्म-हानि के विचार',
    rule_E08: 'उल्टी या तंत्रिका संबंधी लक्षणों के साथ अब तक का सबसे तेज़ सिरदर्द',
    rule_E09: 'पेट में तेज़ दर्द और पेट अकड़ना',
    rule_E10: 'गर्दन में अकड़न या न मिटने वाले चकत्तों के साथ तेज़ बुखार',
    rule_E11: 'सीने का दर्द बांह, जबड़े या पीठ तक फैलना',
    rule_V01: 'रक्त ऑक्सीजन बहुत कम',
    rule_V02: 'बहुत तेज़ बुखार',
    rule_V03: 'खतरनाक रक्तचाप',
    rule_V04: 'खतरनाक हृदय गति',
    rule_V05: 'बहुत तेज़ श्वसन',
    rule_H01: '38.5°C या अधिक बुखार 3+ दिनों से',
    rule_H02: 'लगातार उल्टी, दस्त या निर्जलीकरण',
    rule_H03: 'तेज़ दर्द (7/10 या अधिक)',
    rule_H04: '7 दिनों से अधिक समय से लक्षण',
    rule_H05: 'जोखिम कारक वाला लक्षण',
    rule_H06: '2+ हफ़्तों से लगातार खांसी या घरघराहट',
    rule_H07: 'बिना कारण वज़न घटना, गांठ, या मूत्र/मल में खून',
    rule_H08: 'लक्षण बदतर हो रहे हैं',
    rule_H09: '3 दिनों से अधिक समय से कई लक्षण',
    rule_H10: 'तेज़ सिरदर्द',
    rule_H11: 'बार-बार चक्कर आना या बेहोशी जैसा लगना',
  },
};

/** Strings for a locale (no fallback — every key exists in every locale). */
export function stringsFor(locale: IntakeLocale): IntakeStrings {
  return INTAKE_STRINGS[locale];
}

/** Label for one engine rule id in the given locale. */
export function ruleLabelFor(ruleId: string, locale: IntakeLocale): string {
  const key = `rule_${ruleId}` as keyof IntakeStrings;
  return INTAKE_STRINGS[locale][key] ?? ruleId;
}

/** State title/description keys for a safety state. */
export function stateStrings(
  state: string,
  locale: IntakeLocale,
): { title: string; desc: string } {
  const t = INTAKE_STRINGS[locale];
  const titleKey = `stateTitle_${state}` as keyof IntakeStrings;
  const descKey = `stateDesc_${state}` as keyof IntakeStrings;
  return {
    title: t[titleKey] ?? state,
    desc: t[descKey] ?? '',
  };
}
