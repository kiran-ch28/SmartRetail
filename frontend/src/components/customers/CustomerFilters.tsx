import type { ClusterId, CustomerSortKey, Segment, SortDirection } from '../../data/types';
import { formatInteger } from '../../lib/format';
import { Icon } from '../ui/Icon';

interface CustomerFiltersProps {
  search: string;
  cluster: ClusterId | null;
  sortBy: CustomerSortKey;
  sortDir: SortDirection;
  segments: Segment[];
  total: number;
  activeFilters: number;
  onSearch: (value: string) => void;
  onCluster: (value: ClusterId | null) => void;
  onSortBy: (value: CustomerSortKey) => void;
  onSortDir: (value: SortDirection) => void;
  onReset: () => void;
}

export function CustomerFilters({
  search,
  cluster,
  sortBy,
  sortDir,
  segments,
  total,
  activeFilters,
  onSearch,
  onCluster,
  onSortBy,
  onSortDir,
  onReset,
}: CustomerFiltersProps) {
  return (
    <div className="border-b border-line px-4 py-4 sm:px-5">
      <div className="grid gap-3 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)_minmax(0,1fr)_auto_auto] lg:items-end">
        <div>
          <label htmlFor="customer-search" className="label">
            Search customers
          </label>
          <div className="relative">
            <Icon
              name="search"
              size={15}
              className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-muted"
            />
            <input
              id="customer-search"
              type="search"
              className="input pl-8 pr-8"
              placeholder="Customer ID or segment name"
              value={search}
              onChange={(event) => onSearch(event.target.value)}
              autoComplete="off"
            />
            {search && (
              <button
                type="button"
                className="absolute right-1.5 top-1/2 flex h-6 w-6 -translate-y-1/2 items-center justify-center rounded text-muted hover:bg-surface-3 hover:text-ink"
                onClick={() => onSearch('')}
                aria-label="Clear search"
              >
                <Icon name="close" size={13} />
              </button>
            )}
          </div>
        </div>

        <div>
          <label htmlFor="customer-cluster" className="label">
            Segment
          </label>
          <select
            id="customer-cluster"
            className="select"
            value={cluster === null ? 'all' : String(cluster)}
            onChange={(event) =>
              onCluster(event.target.value === 'all' ? null : (Number(event.target.value) as ClusterId))
            }
          >
            <option value="all">All segments</option>
            {segments.map((segment) => (
              <option key={segment.cluster} value={segment.cluster}>
                Cluster {segment.cluster} · {segment.name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="customer-sort" className="label">
            Sort by
          </label>
          <select
            id="customer-sort"
            className="select"
            value={sortBy}
            onChange={(event) => onSortBy(event.target.value as CustomerSortKey)}
          >
            <option value="customerId">Customer ID</option>
            <option value="recency">Recency</option>
            <option value="frequency">Frequency</option>
            <option value="monetary">Monetary</option>
          </select>
        </div>

        <div>
          <span className="label">Direction</span>
          <button
            type="button"
            className="btn btn-ghost h-[38px]"
            onClick={() => onSortDir(sortDir === 'asc' ? 'desc' : 'asc')}
            aria-label={`Sort ${sortDir === 'asc' ? 'descending' : 'ascending'}`}
            title={`Currently ${sortDir === 'asc' ? 'ascending' : 'descending'}`}
          >
            <Icon
              name="sort"
              size={14}
              className={sortDir === 'desc' ? 'rotate-180' : ''}
            />
            {sortDir === 'asc' ? 'Ascending' : 'Descending'}
          </button>
        </div>

        <button
          type="button"
          className="btn btn-ghost h-[38px]"
          onClick={onReset}
          disabled={activeFilters === 0}
        >
          Clear filters
        </button>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
        <span>
          <span className="font-medium text-ink-2">{formatInteger(total)}</span>{' '}
          {total === 1 ? 'customer' : 'customers'} match the current filters
        </span>
        {cluster !== null && (
          <span className="chip bg-brand-soft text-brand">Cluster {cluster}</span>
        )}
        {search && (
          <span className="chip bg-surface-3 text-ink-2">Search “{search}”</span>
        )}
        {activeFilters > 0 && (
          <span className="text-[0.68rem]">
            {activeFilters} {activeFilters === 1 ? 'filter' : 'filters'} active
          </span>
        )}
      </div>
    </div>
  );
}
