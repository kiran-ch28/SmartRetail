import { Link, useLocation } from 'react-router-dom';
import { isLocalDemo } from '../../data/provider';
import type { DatasetMeta } from '../../data/types';
import { formatDate } from '../../lib/format';
import { useTheme } from '../../lib/theme';
import { Icon } from '../ui/Icon';
import { BrandMark } from './Brand';
import { breadcrumbFor } from './navigation';

interface TopbarProps {
  meta: DatasetMeta | null;
  onOpenMenu: () => void;
}

export function Topbar({ meta, onOpenMenu }: TopbarProps) {
  const location = useLocation();
  const { theme, toggleTheme } = useTheme();
  const breadcrumb = breadcrumbFor(location.pathname);

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-canvas/85 backdrop-blur-md">
      <div className="flex h-16 items-center gap-3 px-4 sm:px-6 lg:px-8">
        <button
          type="button"
          className="btn btn-subtle h-9 w-9 shrink-0 p-0 lg:hidden"
          onClick={onOpenMenu}
          aria-label="Open navigation menu"
        >
          <Icon name="menu" size={19} />
        </button>

        <span className="lg:hidden">
          <BrandMark size={28} />
        </span>

        <div className="min-w-0">
          <nav aria-label="Breadcrumb">
            <ol className="flex items-center gap-1.5 text-[0.78rem]">
              <li className="hidden shrink-0 sm:block">
                <Link
                  to="/"
                  className="font-medium text-muted transition-colors hover:text-ink"
                >
                  SmartRetail
                </Link>
              </li>
              {breadcrumb.crumbs.map((crumb, index) => {
                const current = index === breadcrumb.crumbs.length - 1;
                return (
                  <li key={crumb} className="flex min-w-0 items-center gap-1.5">
                    <span aria-hidden="true" className="hidden text-line-strong sm:inline">
                      /
                    </span>
                    <span
                      className={`truncate ${
                        current ? 'font-semibold text-ink' : 'text-muted'
                      }`}
                      title={crumb}
                    >
                      {crumb}
                    </span>
                  </li>
                );
              })}
            </ol>
          </nav>
        </div>

        <div className="ml-auto flex items-center gap-1.5 sm:gap-2">
          {meta && (
            <span
              className="hidden items-center gap-1.5 rounded-md border border-line bg-surface px-2 py-1 text-[0.68rem] font-medium text-ink-2 xl:inline-flex"
              title={`${meta.dataset.name} · ${meta.dataset.transactionsKept.toLocaleString('en-GB')} retained transaction lines`}
            >
              <Icon name="database" size={12} className="text-muted" />
              UCI Online Retail
            </span>
          )}
          {meta && (
            <span
              className="hidden items-center gap-1.5 rounded-md border border-line bg-surface px-2 py-1 text-[0.68rem] font-medium text-ink-2 md:inline-flex"
              title="RFM reference date: the last transaction date used for Recency"
            >
              <Icon name="calendar" size={12} className="text-muted" />
              Ref. {formatDate(meta.dataset.referenceDate)}
            </span>
          )}
          <Link
            to="/methodology#data-mode"
            className={`chip ${isLocalDemo ? 'bg-warning-soft text-warning' : 'bg-positive-soft text-positive'}`}
            title={
              isLocalDemo
                ? 'This build serves generated fixtures, not the live backend.'
                : 'This build is served by the read-only Phase 8 API.'
            }
          >
            <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden="true" />
            <span className="hidden sm:inline">{isLocalDemo ? 'Local demo' : 'Live API'}</span>
            <span className="sm:hidden">{isLocalDemo ? 'Demo' : 'Live'}</span>
          </Link>
          <button
            type="button"
            onClick={toggleTheme}
            className="btn btn-ghost h-8 w-8 p-0"
            aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
            title={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
          >
            <Icon name={theme === 'dark' ? 'sun' : 'moon'} size={15} />
          </button>
        </div>
      </div>
    </header>
  );
}
