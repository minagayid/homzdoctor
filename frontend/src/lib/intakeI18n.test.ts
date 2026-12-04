import { describe, expect, it } from 'vitest';
import {
  INTAKE_LOCALES,
  INTAKE_STRINGS,
  isIntakeLocale,
  ruleLabelFor,
  stateStrings,
  stringsFor,
  type IntakeLocale,
} from './intakeI18n';

const LOCALES: IntakeLocale[] = ['en', 'ar', 'es', 'de', 'ru', 'zh', 'hi'];

describe('intake i18n — 7 languages, no English fallback', () => {
  it('covers exactly the 7 required locales', () => {
    expect(INTAKE_LOCALES.map((entry) => entry.code)).toEqual(LOCALES);
    expect(Object.keys(INTAKE_STRINGS).sort()).toEqual([...LOCALES].sort());
    expect(isIntakeLocale('ar')).toBe(true);
    expect(isIntakeLocale('fr')).toBe(false);
  });

  it('has every key in every locale, non-empty and translated', () => {
    const keys = Object.keys(INTAKE_STRINGS.en) as Array<keyof (typeof INTAKE_STRINGS)['en']>;
    expect(keys.length).toBeGreaterThan(80);
    for (const locale of LOCALES) {
      const strings = INTAKE_STRINGS[locale];
      for (const key of keys) {
        const value = strings[key];
        expect(typeof value, `${locale}.${key} must be a string`).toBe('string');
        expect(value.trim().length, `${locale}.${key} must not be empty`).toBeGreaterThan(0);
        if (locale !== 'en') {
          // No English fallback: the translated value must differ from English.
          expect(
            value,
            `${locale}.${key} must be translated, not the English text`,
          ).not.toBe(INTAKE_STRINGS.en[key]);
        }
      }
    }
  });

  it('labels every safety-engine rule id in every locale', () => {
    const ruleIds = [
      'E01', 'E02', 'E03', 'E04', 'E05', 'E06', 'E07', 'E08', 'E09', 'E10', 'E11',
      'V01', 'V02', 'V03', 'V04', 'V05',
      'H01', 'H02', 'H03', 'H04', 'H05', 'H06', 'H07', 'H08', 'H09', 'H10', 'H11',
    ];
    for (const locale of LOCALES) {
      for (const id of ruleIds) {
        expect(ruleLabelFor(id, locale).trim().length).toBeGreaterThan(0);
        expect(ruleLabelFor(id, locale)).not.toBe(id);
      }
    }
  });

  it('has a title and description for every safety state in every locale', () => {
    const states = [
      'EMERGENCY_NOW',
      'HUMAN_REVIEW_REQUIRED',
      'LOW_RISK_INFORMATION_ONLY',
      'INSUFFICIENT_DATA',
      'MODEL_UNAVAILABLE',
    ];
    for (const locale of LOCALES) {
      for (const state of states) {
        const { title, desc } = stateStrings(state, locale);
        expect(title.trim().length).toBeGreaterThan(0);
        expect(desc.trim().length).toBeGreaterThan(0);
      }
    }
  });

  it('defaults to Arabic-first copy', () => {
    expect(stringsFor('ar').pageTitle).toBe('إدخال الأعراض');
    expect(stringsFor('zh').pageTitle).toBe('症状登记');
    expect(stringsFor('hi').pageTitle).toBe('लक्षण दर्ज करें');
  });

  it('maps every API vital field to an existing label key', async () => {
    const { INTAKE_VITAL_LABEL_KEYS } = await import('./intakeI18n');
    const keys = Object.keys(INTAKE_STRINGS.en);
    expect(Object.keys(INTAKE_VITAL_LABEL_KEYS).sort()).toEqual([
      'diastolicBp',
      'heartRate',
      'respiratoryRate',
      'spo2',
      'systolicBp',
      'temperatureC',
    ]);
    for (const labelKey of Object.values(INTAKE_VITAL_LABEL_KEYS)) {
      expect(keys).toContain(labelKey);
    }
  });
});
