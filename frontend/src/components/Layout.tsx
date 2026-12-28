import { Suspense } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { useMe, useSignOut } from '../api/queries';
import { LoadingRows } from './ui';

export function Logo() {
  return (
    <span className="inline-flex items-center gap-2 text-lg font-bold tracking-tight whitespace-nowrap">
      <svg viewBox="0 0 32 32" className="size-7" aria-hidden>
        <rect width="32" height="32" rx="4" fill="var(--color-accent-600)" />
        <path d="M12 9l-6 7 6 7M20 9l6 7-6 7" fill="none" stroke="white" strokeWidth="3" />
      </svg>
      CodeGuard AI
    </span>
  );
}

const navClass = ({ isActive }: { isActive: boolean }) =>
  `flex h-14 items-center border-b-2 text-sm font-semibold ${isActive ? 'border-accent-600' : 'border-transparent text-muted hover:text-ink'}`;

export function Layout() {
  const { data: user } = useMe();
  const signOut = useSignOut();
  return (
    <>
      <a href="#main" className="sr-only bg-white p-3 focus:not-sr-only focus:fixed focus:z-50">Skip to content</a>
      <header className="border-b border-line bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-7 px-4 sm:px-6">
          <Link to="/projects" className="flex h-14 items-center"><Logo /></Link>
          <nav aria-label="Main" className="flex gap-6 max-sm:order-last max-sm:w-full">
            <NavLink to="/projects" className={navClass}>Projects</NavLink>
            <NavLink to="/rules" className={navClass}>Rules and model</NavLink>
          </nav>
          <div className="ml-auto flex items-center gap-4 text-sm">
            <span className="text-muted max-sm:hidden">{user?.fullName}</span>
            <button type="button" className="link min-h-10" disabled={signOut.isPending} onClick={() => signOut.mutate()}>Sign out</button>
          </div>
        </div>
      </header>
      <main id="main" className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        <Suspense fallback={<LoadingRows />}><Outlet /></Suspense>
      </main>
    </>
  );
}

export function Breadcrumbs({ items }: { items: { to: string; label: string }[] }) {
  return (
    <nav aria-label="Breadcrumb" className="mb-2 text-sm">
      {items.map(({ to, label }, i) => (
        <span key={to}>{i > 0 && <span className="px-2 text-muted">/</span>}<Link to={to} className="link">{label}</Link></span>
      ))}
    </nav>
  );
}
