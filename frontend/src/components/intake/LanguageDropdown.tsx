import { useEffect, useRef, useState } from 'react';
import { Check, ChevronDown, Globe } from 'lucide-react';
import {
  INTAKE_LOCALES,
  stringsFor,
  type IntakeLocale,
} from '../../lib/intakeI18n';
import { cn } from '../../lib/utils';

/**
 * Language switcher for the intake form — mirrors Innovator's globe
 * dropdown: one button, one scrollable menu, all 7 locales.
 */
export function IntakeLanguageDropdown({
  locale,
  onLocaleChange,
}: {
  locale: IntakeLocale;
  onLocaleChange: (locale: IntakeLocale) => void;
}) {
  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  const current = INTAKE_LOCALES.find((entry) => entry.code === locale) ?? INTAKE_LOCALES[1];
  const t = stringsFor(locale);

  useEffect(() => {
    function onPointerDown(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') setOpen(false);
    }
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, []);

  return (
    <div className="relative" ref={menuRef}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={t.languageLabel}
        title={t.languageLabel}
        className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
      >
        <Globe className="h-4 w-4 text-slate-500" />
        <span>{current.label}</span>
        <ChevronDown
          className={cn('h-4 w-4 text-slate-400 transition-transform', open && 'rotate-180')}
        />
      </button>
      {open && (
        <div
          role="listbox"
          aria-label={t.languageLabel}
          className="absolute end-0 z-20 mt-2 max-h-72 w-48 overflow-y-auto rounded-xl border border-slate-200 bg-white py-1 shadow-lg"
        >
          {INTAKE_LOCALES.map((entry) => (
            <button
              key={entry.code}
              type="button"
              role="option"
              aria-selected={entry.code === locale}
              onClick={() => {
                onLocaleChange(entry.code);
                setOpen(false);
              }}
              className={cn(
                'flex w-full items-center justify-between px-3 py-2 text-start text-sm transition hover:bg-slate-100',
                entry.code === locale
                  ? 'font-semibold text-teal-700'
                  : 'text-slate-700',
              )}
            >
              <span>{entry.label}</span>
              {entry.code === locale && <Check className="h-4 w-4 text-teal-600" />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
