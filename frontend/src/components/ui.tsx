// Small building blocks shared by every page.
import { useId, type ButtonHTMLAttributes, type ReactElement, type ReactNode, cloneElement } from 'react';
import { CircleAlert, Inbox } from 'lucide-react';

const buttonStyles = {
  primary: 'bg-accent-600 text-white hover:bg-accent-700',
  secondary: 'border border-line bg-white text-ink hover:bg-canvas',
  danger: 'border border-critical/40 bg-white text-critical hover:bg-critical/5',
};
export const buttonClass = (variant: keyof typeof buttonStyles = 'primary') =>
  `inline-flex min-h-10 items-center justify-center gap-2 rounded px-4 py-2 text-sm font-semibold
   whitespace-nowrap transition-colors disabled:cursor-not-allowed disabled:opacity-55 ${buttonStyles[variant]}`;

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: keyof typeof buttonStyles;
  busy?: boolean;
}
export function Button({ variant, busy, disabled, className = '', children, ...rest }: ButtonProps) {
  return (
    <button type="button" className={`${buttonClass(variant)} ${className}`} disabled={disabled || busy} {...rest}>
      {busy ? 'Please wait…' : children}
    </button>
  );
}

/** Connects a label, hint and error message to one form control. */
export function Field({ label, error, hint, children }: {
  label: string;
  error?: string;
  hint?: string;
  children: ReactElement<Record<string, unknown>>;
}) {
  const id = useId();
  const message = error ?? hint;
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-semibold">{label}</label>
      {cloneElement(children, {
        id,
        'aria-invalid': error ? true : undefined,
        'aria-describedby': message ? `${id}-message` : undefined,
      })}
      {message && (
        <p id={`${id}-message`} className={`mt-1.5 text-sm ${error ? 'text-critical' : 'text-muted'}`}>{message}</p>
      )}
    </div>
  );
}

export function PageHeader({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
        {description && <p className="mt-1 max-w-prose text-muted">{description}</p>}
      </div>
      {action}
    </header>
  );
}

export function Alert({ error }: { error: Error | null }) {
  if (!error) return null;
  return (
    <p role="alert" className="flex items-start gap-2 rounded bg-critical/10 px-3 py-2.5 text-sm text-critical">
      <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
      {error.message}
    </p>
  );
}

export function EmptyState({ title, text, action }: { title: string; text: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-14 text-center">
      <Inbox className="mb-3 size-8 text-muted" strokeWidth={1.5} aria-hidden />
      <h2 className="font-semibold">{title}</h2>
      <p className="mt-1 mb-5 max-w-sm text-sm text-muted">{text}</p>
      {action}
    </div>
  );
}

export function LoadingRows({ rows = 5 }: { rows?: number }) {
  return (
    <div role="status" aria-label="Loading" className="space-y-3 p-4">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="h-12 animate-pulse rounded bg-canvas" />
      ))}
    </div>
  );
}

/** Shows loading or error for a query, and the children once data has arrived. */
export function QueryState<T>({ query, children }: {
  query: { data: T | undefined; error: Error | null; refetch: () => unknown };
  children: (data: T) => ReactNode;
}) {
  if (query.data !== undefined) return children(query.data);
  if (!query.error) return <LoadingRows />;
  return (
    <div role="alert" className="flex flex-col items-center px-6 py-14 text-center">
      <CircleAlert className="mb-3 size-8 text-critical" strokeWidth={1.5} aria-hidden />
      <h2 className="font-semibold">This could not be loaded</h2>
      <p className="mt-1 mb-5 text-sm text-muted">{query.error.message}</p>
      <Button variant="secondary" onClick={() => query.refetch()}>Try again</Button>
    </div>
  );
}
