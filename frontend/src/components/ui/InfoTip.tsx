import { useEffect, useId, useRef, useState, type ReactNode } from 'react';
import { Icon } from './Icon';

interface InfoTipProps {
  /** Short name of the concept, used in the accessible button label. */
  label: string;
  children: ReactNode;
  align?: 'left' | 'right';
}

/**
 * A click/keyboard-triggered explanation panel. Hover-only hints are deliberately avoided so
 * the explanation is reachable on touch devices and by keyboard.
 */
export function InfoTip({ label, children, align = 'left' }: InfoTipProps) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const wrapperRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      if (!wrapperRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  return (
    <span className="relative inline-flex align-middle" ref={wrapperRef}>
      <button
        type="button"
        className="inline-flex h-5 w-5 items-center justify-center rounded-full text-muted transition-colors hover:bg-surface-3 hover:text-ink"
        aria-label={`Explain ${label}`}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((value) => !value)}
      >
        <Icon name="info" size={13} />
      </button>
      {open && (
        <span
          role="tooltip"
          id={panelId}
          className={`absolute bottom-full z-40 mb-2 w-64 rounded-lg border border-line bg-surface p-3 text-xs font-normal leading-relaxed text-ink-2 shadow-[var(--shadow-pop)] ${
            align === 'right' ? 'right-0' : 'left-0'
          }`}
        >
          {children}
        </span>
      )}
    </span>
  );
}
