import { NavLink } from 'react-router-dom';
import { isLocalDemo } from '../../data/provider';
import type { DatasetMeta } from '../../data/types';
import { formatDate, formatInteger } from '../../lib/format';
import { Brand, BrandMark } from './Brand';
import { Icon } from '../ui/Icon';
import { NAV_ITEMS } from './navigation';

interface SidebarProps {
  meta: DatasetMeta | null;
  collapsed: boolean;
  onToggleCollapse: () => void;
}

function NavItems({ collapsed, onNavigate }: { collapsed: boolean; onNavigate?: () => void }) {
  return (
    <nav aria-label="Primary" className="flex flex-1 flex-col gap-5 overflow-y-auto px-3 py-4">
      {(['Analytics', 'Project'] as const).map((group) => (
        <div key={group}>
          <p
            className={`mb-1.5 px-2 text-[0.6rem] font-semibold uppercase tracking-[0.12em] text-muted ${
              collapsed ? 'sr-only' : ''
            }`}
          >
            {group}
          </p>
          <ul className="space-y-0.5">
            {NAV_ITEMS.filter((item) => item.group === group).map((item) => (
              <li key={item.path}>
                <NavLink
                  to={item.path}
                  end={item.path === '/'}
                  onClick={onNavigate}
                  title={collapsed ? item.label : undefined}
                  className={`nav-link ${collapsed ? 'justify-center px-2' : ''}`}
                >
                  <Icon name={item.icon} size={18} className="shrink-0" />
                  <span className={collapsed ? 'sr-only' : 'truncate'}>{item.label}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </nav>
  );
}

function SourceSummary({ meta }: { meta: DatasetMeta | null }) {
  return (
    <div className="rounded-lg border border-line bg-surface-2 p-3">
      <p className="flex items-center gap-1.5 text-[0.65rem] font-semibold uppercase tracking-[0.08em] text-muted">
        <Icon name="database" size={12} />
        Data source
      </p>
      <p className="mt-1 truncate text-xs font-medium text-ink">
        {meta ? meta.dataset.name : 'Loading dataset…'}
      </p>
      <dl className="mt-2 space-y-1 text-[0.68rem] text-muted">
        <div className="flex justify-between gap-2">
          <dt>Customers</dt>
          <dd className="font-medium text-ink-2">
            {meta ? formatInteger(meta.dataset.customers) : '—'}
          </dd>
        </div>
        <div className="flex justify-between gap-2">
          <dt>Reference</dt>
          <dd className="font-medium text-ink-2">
            {meta ? formatDate(meta.dataset.referenceDate) : '—'}
          </dd>
        </div>
      </dl>
      <p
        className={`mt-2 flex items-center gap-1.5 text-[0.62rem] ${
          isLocalDemo ? 'text-warning' : 'text-positive'
        }`}
      >
        <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden="true" />
        {isLocalDemo ? 'Local demo data' : 'Live API · read-only'}
      </p>
    </div>
  );
}

export function Sidebar({ meta, collapsed, onToggleCollapse }: SidebarProps) {
  return (
    <aside
      style={{ width: collapsed ? 76 : 264 }}
      className="sticky top-0 hidden h-screen shrink-0 flex-col border-r border-line bg-surface transition-[width] duration-200 lg:flex"
    >
      <div
        className={`flex h-16 items-center border-b border-line ${
          collapsed ? 'justify-center px-3' : 'px-4'
        }`}
      >
        {collapsed ? <BrandMark /> : <Brand />}
      </div>

      <NavItems collapsed={collapsed} />

      {!collapsed && (
        <div className="border-t border-line p-3">
          <SourceSummary meta={meta} />
        </div>
      )}

      <div className={`border-t border-line p-3 ${collapsed ? 'flex justify-center' : ''}`}>
        <button
          type="button"
          onClick={onToggleCollapse}
          className={`btn btn-subtle w-full text-xs ${collapsed ? 'px-2' : 'justify-start'}`}
          aria-pressed={collapsed}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          <Icon
            name="collapse"
            size={16}
            className={collapsed ? 'rotate-180' : ''}
          />
          {!collapsed && <span>Collapse</span>}
        </button>
      </div>
    </aside>
  );
}

export function MobileSidebar({
  open,
  meta,
  onClose,
}: {
  open: boolean;
  meta: DatasetMeta | null;
  onClose: () => void;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 lg:hidden">
      <div
        className="absolute inset-0 bg-[rgb(8_15_28/0.55)] backdrop-blur-[2px]"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Navigation menu"
        className="relative flex h-full w-[280px] flex-col border-r border-line bg-surface shadow-[var(--shadow-pop)]"
      >
        <div className="flex h-16 items-center justify-between border-b border-line px-4">
          <Brand showTagline={false} />
          <button
            type="button"
            onClick={onClose}
            className="btn btn-subtle h-8 w-8 p-0"
            aria-label="Close navigation"
          >
            <Icon name="close" size={16} />
          </button>
        </div>
        <NavItems collapsed={false} onNavigate={onClose} />
        <div className="border-t border-line p-3">
          <SourceSummary meta={meta} />
        </div>
      </div>
    </div>
  );
}
