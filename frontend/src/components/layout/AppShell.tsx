import { Suspense, useEffect, useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { dataProvider, isLocalDemo } from '../../data/provider';
import { useAsync } from '../../hooks/useAsync';
import { formatTimestamp } from '../../lib/format';
import { PageLoadingState } from '../ui/AsyncStates';
import { MobileSidebar, Sidebar } from './Sidebar';
import { Topbar } from './Topbar';

const SIDEBAR_KEY = 'smartretail-sidebar-collapsed';

export function AppShell() {
  const location = useLocation();
  const { data: meta } = useAsync(() => dataProvider.getMeta(), 'meta');
  const [collapsed, setCollapsed] = useState(() => {
    try {
      return localStorage.getItem(SIDEBAR_KEY) === 'true';
    } catch {
      return false;
    }
  });
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    try {
      localStorage.setItem(SIDEBAR_KEY, String(collapsed));
    } catch {
      // Storage can be unavailable; the layout still works for this session.
    }
  }, [collapsed]);

  useEffect(() => {
    setMobileOpen(false);
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, [location.pathname]);

  useEffect(() => {
    if (!mobileOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMobileOpen(false);
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [mobileOpen]);

  return (
    <div className="min-h-screen lg:flex">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-[60] focus:rounded-md focus:bg-surface focus:px-3 focus:py-2 focus:text-sm focus:shadow-lg"
      >
        Skip to content
      </a>

      <Sidebar
        meta={meta}
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((value) => !value)}
      />
      <MobileSidebar open={mobileOpen} meta={meta} onClose={() => setMobileOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar meta={meta} onOpenMenu={() => setMobileOpen(true)} />

        <main
          id="main-content"
          className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8"
        >
          <div className="page-enter" key={location.pathname}>
            <Suspense fallback={<PageLoadingState label="Loading page…" />}>
              <Outlet />
            </Suspense>
          </div>
        </main>

        <footer className="border-t border-line px-4 py-5 text-xs text-muted sm:px-6 lg:px-8">
          <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2">
            <p>
              SmartRetail · Stability-verified customer segmentation ·{' '}
              <Link to="/methodology#data-mode" className="underline hover:text-ink">
                {isLocalDemo ? 'local demo data' : 'live API data'}
              </Link>
              {meta
                ? isLocalDemo
                  ? ` generated ${formatTimestamp(meta.generatedAt)}`
                  : ` · artifacts dated ${formatTimestamp(meta.generatedAt)}`
                : ''}
            </p>
            <p className="flex flex-wrap items-center gap-3">
              <Link to="/stability" className="hover:text-ink">
                Stability evidence
              </Link>
              <Link to="/about" className="hover:text-ink">
                About
              </Link>
              <span className="text-line-strong" aria-hidden="true">
                |
              </span>
              <span>No backend connected</span>
            </p>
          </div>
        </footer>
      </div>
    </div>
  );
}
