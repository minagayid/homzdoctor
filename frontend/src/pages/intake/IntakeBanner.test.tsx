import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import { IntakeBanner } from './IntakeBanner';
import { stateStrings, stringsFor } from '../../lib/intakeI18n';

describe('synthetic intake results', () => {
  for (const locale of ['ar', 'en'] as const) {
    for (const state of ['EMERGENCY_NOW', 'INSUFFICIENT_DATA']) {
      it('renders ' + state + ' in ' + locale, () => {
        const emergency = state === 'EMERGENCY_NOW';
        const html = renderToStaticMarkup(
          <IntakeBanner locale={locale} result={{ state, emergency }} />,
        );
        const copy = stateStrings(state, locale);
        expect(html).toContain(copy.title);
        expect(html).toContain(copy.desc);
        expect(html).toContain(emergency ? 'role="alert"' : 'role="status"');
        expect(html.includes(stringsFor(locale).emergencyCallNow)).toBe(emergency);
      });
    }
  }
});
