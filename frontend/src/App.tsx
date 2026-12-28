import { lazy } from 'react';
import { Link, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom';
import { useMe } from './api/queries';
import { Layout } from './components/Layout';
import { buttonClass, EmptyState, QueryState } from './components/ui';
import { Landing, Login, Register } from './pages/Public';
import ProjectsPage from './pages/ProjectsPage';

const ProjectPage = lazy(() => import('./pages/ProjectPage'));
const ReviewPage = lazy(() => import('./pages/ReviewPage'));
const FilePage = lazy(() => import('./pages/FilePage'));
const RulesPage = lazy(() => import('./pages/RulesPage'));

function RequireSignIn() {
  const { data: user } = useMe();
  const { pathname } = useLocation();
  return user ? <Outlet /> : <Navigate to="/login" state={{ from: pathname }} replace />;
}

function PublicOnly() {
  const { data: user } = useMe();
  const from = (useLocation().state as { from?: string } | null)?.from;
  return user ? <Navigate to={from ?? '/projects'} replace /> : <Outlet />;
}

export default function App() {
  return (
    <QueryState query={useMe()}>
      {() => (
        <Routes>
          <Route element={<PublicOnly />}>
            <Route path="/" element={<Landing />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
          </Route>
          <Route element={<RequireSignIn />}>
            <Route element={<Layout />}>
              <Route path="/projects" element={<ProjectsPage />} />
              <Route path="/projects/:id" element={<ProjectPage />} />
              <Route path="/reviews/:id" element={<ReviewPage />} />
              <Route path="/files/:id" element={<FilePage />} />
              <Route path="/rules" element={<RulesPage />} />
            </Route>
          </Route>
          <Route path="*" element={
            <main className="pt-20">
              <EmptyState title="Page not found" text="The link may be old or mistyped."
                action={<Link to="/" className={buttonClass()}>Go to the home page</Link>} />
            </main>
          } />
        </Routes>
      )}
    </QueryState>
  );
}
