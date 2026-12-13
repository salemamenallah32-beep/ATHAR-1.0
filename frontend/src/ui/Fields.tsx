import { useId, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes } from "react";

interface Base { label: string; hint?: string; error?: string }

function Wrapper({ id, label, hint, error, children }: Base & { id: string; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-label font-semibold">{label}</label>
      {children}
      {hint && !error && <p id={`${id}-hint`} className="mt-1 text-caption text-muted">{hint}</p>}
      {error && <p id={`${id}-err`} role="alert" className="mt-1 text-caption font-medium text-raspberry-ink">{error}</p>}
    </div>
  );
}

const CONTROL = "min-h-11 w-full rounded-xl border bg-surface px-3 py-2 text-body text-navy placeholder:text-muted";
const border = (e?: string) => (e ? "border-raspberry" : "border-line");
const describe = (id: string, p: Base) => (p.error ? `${id}-err` : p.hint ? `${id}-hint` : undefined);

export function TextField({ label, hint, error, ...p }: Base & InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  return (
    <Wrapper id={id} label={label} hint={hint} error={error}>
      <input id={id} aria-invalid={!!error} aria-describedby={describe(id, { label, hint, error })}
             className={`${CONTROL} ${border(error)}`} {...p} />
    </Wrapper>
  );
}

export function SelectField({ label, hint, error, children, ...p }: Base & SelectHTMLAttributes<HTMLSelectElement>) {
  const id = useId();
  return (
    <Wrapper id={id} label={label} hint={hint} error={error}>
      <select id={id} aria-invalid={!!error} aria-describedby={describe(id, { label, hint, error })}
              className={`${CONTROL} ${border(error)}`} {...p}>{children}</select>
    </Wrapper>
  );
}

export function TextareaField({ label, hint, error, ...p }: Base & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const id = useId();
  return (
    <Wrapper id={id} label={label} hint={hint} error={error}>
      <textarea id={id} rows={4} aria-invalid={!!error} aria-describedby={describe(id, { label, hint, error })}
                className={`${CONTROL} ${border(error)}`} {...p} />
    </Wrapper>
  );
}
