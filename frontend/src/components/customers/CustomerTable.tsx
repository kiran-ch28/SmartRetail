import type { Customer, CustomerPage, CustomerSortKey, SortDirection } from '../../data/types';
import { clusterColor } from '../../lib/clusters';
import { formatCurrency, formatInteger } from '../../lib/format';
import { Icon } from '../ui/Icon';
import { TableLoadingState } from '../ui/AsyncStates';

const COLUMNS: Array<{ key: CustomerSortKey | 'segment'; label: string; numeric?: boolean }> = [
  { key: 'customerId', label: 'Customer' },
  { key: 'segment', label: 'Segment' },
  { key: 'recency', label: 'Recency', numeric: true },
  { key: 'frequency', label: 'Frequency', numeric: true },
  { key: 'monetary', label: 'Monetary', numeric: true },
];

interface CustomerTableProps {
  page: CustomerPage | null;
  loading: boolean;
  sortBy: CustomerSortKey;
  sortDir: SortDirection;
  onSort: (key: CustomerSortKey) => void;
  onSelect: (customer: Customer) => void;
}

export function CustomerTable({
  page,
  loading,
  sortBy,
  sortDir,
  onSort,
  onSelect,
}: CustomerTableProps) {
  if (loading && !page) return <TableLoadingState rows={8} />;

  return (
    <div className="overflow-x-auto">
      <table className="table-base">
        <caption className="sr-only">
          Customer RFM records. Values are original, untransformed units.
        </caption>
        <thead>
          <tr>
            {COLUMNS.map((column) => {
              const sortable = column.key !== 'segment';
              const active = sortable && sortBy === column.key;
              return (
                <th
                  key={column.key}
                  scope="col"
                  className={column.numeric ? 'numeric' : undefined}
                  aria-sort={active ? (sortDir === 'asc' ? 'ascending' : 'descending') : undefined}
                >
                  {sortable ? (
                    <button
                      type="button"
                      onClick={() => onSort(column.key as CustomerSortKey)}
                      className={`inline-flex items-center gap-1 uppercase tracking-[0.05em] transition-colors hover:text-ink ${
                        active ? 'text-ink' : ''
                      }`}
                    >
                      {column.label}
                      <Icon
                        name="sort"
                        size={11}
                        className={active ? 'text-brand' : 'text-line-strong'}
                      />
                      <span className="sr-only">
                        {active
                          ? `sorted ${sortDir === 'asc' ? 'ascending' : 'descending'}`
                          : 'sort by this column'}
                      </span>
                    </button>
                  ) : (
                    column.label
                  )}
                </th>
              );
            })}
            <th scope="col" className="numeric">
              Actions
            </th>
          </tr>
        </thead>
        <tbody>
          {page?.items.map((customer) => (
            <tr key={customer.customerId}>
              <td>
                <button
                  type="button"
                  onClick={() => onSelect(customer)}
                  className="font-medium tabular-nums text-ink underline-offset-2 hover:underline"
                >
                  {customer.customerId}
                </button>
              </td>
              <td>
                <span className="inline-flex items-center gap-1.5">
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: clusterColor(customer.cluster) }}
                    aria-hidden="true"
                  />
                  <span className="max-w-[13rem] truncate" title={customer.segment}>
                    {customer.segment}
                  </span>
                </span>
              </td>
              <td className="numeric">{formatInteger(customer.recencyDays)} d</td>
              <td className="numeric">{formatInteger(customer.frequency)}</td>
              <td className="numeric text-ink">{formatCurrency(customer.monetary)}</td>
              <td className="numeric">
                <button
                  type="button"
                  className="btn btn-subtle h-7 px-2 text-[0.7rem]"
                  onClick={() => onSelect(customer)}
                  aria-label={`View customer ${customer.customerId}`}
                >
                  View
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
