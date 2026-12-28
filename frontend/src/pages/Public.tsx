import { useState, type FormEvent, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { useSignIn } from '../api/queries';
import { CodeLine } from '../components/CodeLine';
import { Logo } from '../components/Layout';
import { SeverityTag } from '../components/Severity';
import { Alert, Button, buttonClass, Field } from '../components/ui';
import { highlight } from '../lib/highlight';

// A real problem CodeGuard found in Requests, in the version of July 2024.
const example = `zip_file = zipfile.ZipFile(archive)
if member not in zip_file.namelist():
    return path`;

const points = [
  ['Know what changed', 'Each review is compared with the last one. You see what is new and what was fixed, even when code moves to another line.'],
  ['Read the right file first', 'Files are ordered by the seriousness of their findings, then by a risk score trained on 2,319 files from real projects.'],
  ['Decide once', 'Dismiss a finding with a note, and the decision carries over to later reviews.'],
];

export function Landing() {
  return (
    <div className="min-h-dvh bg-white">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
        <Logo /><Link to="/login" className={buttonClass('secondary')}>Sign in</Link>
      </header>
      <main>
        <section className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-14 sm:px-6 lg:grid-cols-2 lg:py-20">
          <div>
            <h1 className="text-4xl leading-[1.1] font-bold tracking-tight sm:text-5xl">Find the bug before the reviewer does.</h1>
            <p className="mt-5 max-w-lg text-lg text-muted">
              CodeGuard reads your Python code, explains each problem on the line where it happens, and tracks what you fix. Your code is analysed, never run.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-5">
              <Link to="/register" className={buttonClass()}>Review some code</Link>
              <Link to="/login" className="link">I have an account</Link>
            </div>
          </div>
          <figure className="panel overflow-hidden">
            <figcaption className="border-b border-line px-4 py-3 text-sm text-muted">Found in the Requests library, utils.py</figcaption>
            <div className="overflow-x-auto py-3 font-mono text-xs leading-6">
              {highlight(example).map((tokens, i) => <CodeLine key={i} number={291 + i} tokens={tokens} marked={i === 0} />)}
            </div>
            <div className="border-t border-l-4 border-t-line border-l-medium px-4 py-3">
              <p className="flex flex-wrap items-center gap-3 font-semibold">Resource may stay open <SeverityTag severity="MEDIUM" /></p>
              <p className="mt-1 text-sm text-muted">The zip file is never closed. Open it in a “with” statement.</p>
            </div>
          </figure>
        </section>
        <section className="border-t border-line bg-canvas">
          <div className="mx-auto grid max-w-6xl gap-10 px-4 py-14 sm:px-6 md:grid-cols-3">
            {points.map(([title, text]) => (
              <div key={title}><h2 className="text-lg font-bold">{title}</h2><p className="mt-2 text-muted">{text}</p></div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}

function AccountPage({ title, children, footer }: { title: string; children: ReactNode; footer: ReactNode }) {
  return (
    <main className="flex min-h-dvh flex-col items-center px-4 py-10 sm:justify-center">
      <Link to="/"><Logo /></Link>
      <div className="panel mt-6 w-full max-w-sm p-6"><h1 className="mb-5 text-xl font-bold">{title}</h1>{children}</div>
      <p className="mt-5 text-sm text-muted">{footer}</p>
    </main>
  );
}

const emailError = (value: string) => (/^\S+@\S+\.\S+$/.test(value.trim()) ? '' : 'Enter a valid email, like name@example.com.');

/** One form for both pages: registering only adds a name and a password rule. */
function AccountForm({ mode }: { mode: 'login' | 'register' }) {
  const isNew = mode === 'register';
  const send = useSignIn(isNew ? '/auth/register' : '/auth/login');
  const [form, setForm] = useState({ fullName: '', email: '', password: '' });
  const [errors, setErrors] = useState({ fullName: '', email: '', password: '' });
  const bind = (name: keyof typeof form) => ({
    value: form[name],
    onChange: (e: { target: { value: string } }) => setForm({ ...form, [name]: e.target.value }),
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    const found = {
      fullName: isNew && !form.fullName.trim() ? 'Enter your name.' : '',
      email: emailError(form.email),
      password: isNew && form.password.length < 8 ? 'Use at least 8 characters.' : form.password ? '' : 'Enter your password.',
    };
    setErrors(found);
    if (found.fullName || found.email || found.password) return;
    const login = { email: form.email.trim(), password: form.password };
    send.mutate(isNew ? { ...login, fullName: form.fullName.trim() } : login);
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      <Alert error={send.error} />
      {isNew && <Field label="Full name" error={errors.fullName}><input className="input" autoComplete="name" maxLength={100} {...bind('fullName')} /></Field>}
      <Field label="Email" error={errors.email}><input className="input" type="email" autoComplete="email" {...bind('email')} /></Field>
      <Field label="Password" error={errors.password} hint={isNew ? 'At least 8 characters.' : undefined}>
        <input className="input" type="password" maxLength={128} autoComplete={isNew ? 'new-password' : 'current-password'} {...bind('password')} />
      </Field>
      <Button type="submit" className="w-full" busy={send.isPending}>{isNew ? 'Create account' : 'Sign in'}</Button>
    </form>
  );
}

export const Login = () => (
  <AccountPage title="Sign in" footer={<>New here? <Link to="/register" className="link">Create an account</Link></>}>
    <AccountForm key="login" mode="login" />
  </AccountPage>
);

export const Register = () => (
  <AccountPage title="Create an account" footer={<>Already registered? <Link to="/login" className="link">Sign in</Link></>}>
    <AccountForm key="register" mode="register" />
  </AccountPage>
);
