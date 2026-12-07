import { pageWindow } from '../../lib/customers';
import { formatInteger } from '../../lib/format';
import { Icon } from './Icon';

interface PaginationProps {
  page: number;
  pageCount: number;
  total: number;
  pageSize: number;
  onPageChange: (page: number) => void;
}

export function Pagination({ page, pageCount, total, pageSize, onPageChange }: PaginationProps) {
  const start = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const end = Math.min(page * pageSize, total);

  return (
    <nav
      aria-label="Customer table pagination"
      className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-4 py-3"
    >
      <p className="text-xs text-muted">
        Showing <span className="font-medium text-ink-2">{formatInteger(start)}</span>–
        <span className="font-medium text-ink-2">{formatInteger(end)}</span> of{' '}
        <span className="font-medium text-ink-2">{formatInteger(total)}</span> customers
      </p>
      <div className="flex items-center gap-1">
        <button
          type="button"
          className="btn btn-subtle h-8 px-2"
          onClick={() => onPageChange(page - 1)}
          disabled={page <= 1}
          aria-label="Previous page"
        >
          <Icon name="chevron-left" size={15} />
        </button>
        {pageWindow(page, pageCount).map((entry, index) =>
          entry === null ? (
            <span key={`gap-${index}`} className="px-1 text-xs text-muted" aria-hidden="true">
              …
            </span>
          ) : (
            <button
              key={entry}
              type="button"
              className={`h-8 min-w-8 rounded-md px-2 text-xs font-medium transition-colors ${
                entry === page
                  ? 'bg-brand-soft text-brand'
                  : 'text-muted hover:bg-surface-2 hover:text-ink'
              }`}
              aria-label={`Page ${entry}`}
              aria-current={entry === page ? 'page' : undefined}
              onClick={() => onPageChange(entry)}
            >
              {entry}
            </button>
          ),
        )}
        <button
          type="button"
          className="btn btn-subtle h-8 px-2"
          onClick={() => onPageChange(page + 1)}
          disabled={page >= pageCount}
          aria-label="Next page"
        >
          <Icon name="chevron-right" size={15} />
        </button>
      </div>
    </nav>
  );
}
