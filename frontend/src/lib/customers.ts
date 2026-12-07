import type {
  Customer,
  CustomerPage,
  CustomerQuery,
  CustomerSortKey,
  SortDirection,
} from '../data/types';

/**
 * Pure query helpers used by the data provider and the Customer Explorer.
 *
 * Keeping filtering, ordering and pagination here means the same rules are unit-tested and
 * a future API provider can implement identical semantics server-side.
 */

export const DEFAULT_PAGE_SIZE = 25;

export const SORTABLE_FIELDS: CustomerSortKey[] = [
  'customerId',
  'recency',
  'frequency',
  'monetary',
];

const COMPARATORS: Record<CustomerSortKey, (customer: Customer) => number> = {
  customerId: (customer) => customer.customerId,
  recency: (customer) => customer.recencyDays,
  frequency: (customer) => customer.frequency,
  monetary: (customer) => customer.monetary,
};

export function filterCustomers(customers: Customer[], query: CustomerQuery): Customer[] {
  const search = (query.search ?? '').trim().toLowerCase();
  const cluster = query.cluster ?? null;
  if (!search && cluster === null) return customers;
  return customers.filter((customer) => {
    if (cluster !== null && customer.cluster !== cluster) return false;
    if (!search) return true;
    return (
      String(customer.customerId).includes(search) ||
      customer.segment.toLowerCase().includes(search)
    );
  });
}

export function sortCustomers(
  customers: Customer[],
  sortBy: CustomerSortKey,
  direction: SortDirection,
): Customer[] {
  const read = COMPARATORS[sortBy] ?? COMPARATORS.customerId;
  const factor = direction === 'asc' ? 1 : -1;
  return [...customers].sort((left, right) => factor * (read(left) - read(right)));
}

export function paginateCustomers(
  customers: Customer[],
  page: number,
  pageSize: number,
): CustomerPage {
  const safeSize = Math.max(1, Math.floor(pageSize));
  const pageCount = Math.max(1, Math.ceil(customers.length / safeSize));
  const safePage = Math.min(Math.max(1, Math.floor(page)), pageCount);
  const start = (safePage - 1) * safeSize;
  return {
    items: customers.slice(start, start + safeSize),
    total: customers.length,
    page: safePage,
    pageSize: safeSize,
    pageCount,
  };
}

/** Applies the full query in one place so local and future server semantics cannot drift. */
export function queryCustomers(customers: Customer[], query: CustomerQuery): CustomerPage {
  const filtered = filterCustomers(customers, query);
  const sorted = sortCustomers(
    filtered,
    query.sortBy ?? 'customerId',
    query.sortDir ?? 'asc',
  );
  return paginateCustomers(sorted, query.page ?? 1, query.pageSize ?? DEFAULT_PAGE_SIZE);
}

/** Page numbers to show: first, last, current ±1, with `null` marking an ellipsis. */
export function pageWindow(page: number, pageCount: number): Array<number | null> {
  if (pageCount <= 7) {
    return Array.from({ length: pageCount }, (_, index) => index + 1);
  }
  const pages = new Set<number>([1, pageCount, page - 1, page, page + 1]);
  const ordered = [...pages].filter((value) => value >= 1 && value <= pageCount).sort((a, b) => a - b);
  const result: Array<number | null> = [];
  let previous = 0;
  for (const value of ordered) {
    if (previous && value - previous > 1) result.push(null);
    result.push(value);
    previous = value;
  }
  return result;
}
