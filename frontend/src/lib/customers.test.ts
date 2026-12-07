import { describe, expect, it } from 'vitest';
import {
  DEFAULT_PAGE_SIZE,
  filterCustomers,
  pageWindow,
  paginateCustomers,
  queryCustomers,
  sortCustomers,
} from './customers';
import type { Customer } from '../data/types';

const customer = (overrides: Partial<Customer>): Customer => ({
  customerId: 1,
  recencyDays: 10,
  frequency: 2,
  monetary: 100,
  lineItems: 5,
  firstPurchaseDate: '2011-01-01',
  lastPurchaseDate: '2011-02-01',
  cluster: 0,
  segment: 'moderate',
  ...overrides,
});

const customers: Customer[] = [
  customer({
    customerId: 1001,
    recencyDays: 2,
    frequency: 9,
    monetary: 5000,
    cluster: 2,
    segment: 'high value',
  }),
  customer({
    customerId: 1002,
    recencyDays: 300,
    frequency: 1,
    monetary: 20,
    cluster: 1,
    segment: 'lapsed',
  }),
  customer({
    customerId: 1003,
    recencyDays: 50,
    frequency: 4,
    monetary: 900,
    cluster: 0,
    segment: 'moderate',
  }),
  customer({
    customerId: 2004,
    recencyDays: 20,
    frequency: 6,
    monetary: 2500,
    cluster: 2,
    segment: 'high value',
  }),
];

describe('filterCustomers', () => {
  it('returns all customers when no filter is set', () => {
    expect(filterCustomers(customers, {})).toHaveLength(4);
  });

  it('matches a partial numeric customer id', () => {
    expect(filterCustomers(customers, { search: '100' }).map((row) => row.customerId)).toEqual([
      1001, 1002, 1003,
    ]);
  });

  it('matches the descriptive segment name case-insensitively', () => {
    expect(filterCustomers(customers, { search: 'MODERATE' }).map((row) => row.customerId)).toEqual([
      1003,
    ]);
  });

  it('filters by cluster', () => {
    expect(filterCustomers(customers, { cluster: 1 }).map((row) => row.customerId)).toEqual([1002]);
  });

  it('combines search and cluster filters', () => {
    expect(
      filterCustomers(customers, { search: '10', cluster: 2 }).map((row) => row.customerId),
    ).toEqual([1001]);
  });

  it('ignores surrounding whitespace in the search term', () => {
    expect(filterCustomers(customers, { search: '  1002  ' })).toHaveLength(1);
  });
});

describe('sortCustomers', () => {
  it('sorts monetary descending without mutating the input', () => {
    const original = [...customers];
    expect(
      sortCustomers(customers, 'monetary', 'desc').map((row) => row.monetary),
    ).toEqual([5000, 2500, 900, 20]);
    expect(customers).toEqual(original);
  });

  it('sorts recency ascending', () => {
    expect(
      sortCustomers(customers, 'recency', 'asc').map((row) => row.recencyDays),
    ).toEqual([2, 20, 50, 300]);
  });
});

describe('pagination', () => {
  it('clamps the page into range', () => {
    const page = paginateCustomers(customers, 99, 2);
    expect(page.page).toBe(2);
    expect(page.items.map((row) => row.customerId)).toEqual([1003, 2004]);
    expect(page.pageCount).toBe(2);
  });

  it('reports an empty page without dividing by zero', () => {
    const page = paginateCustomers([], 1, DEFAULT_PAGE_SIZE);
    expect(page.total).toBe(0);
    expect(page.pageCount).toBe(1);
    expect(page.items).toEqual([]);
  });

  it('builds a compact page window with ellipses', () => {
    expect(pageWindow(1, 5)).toEqual([1, 2, 3, 4, 5]);
    expect(pageWindow(1, 20)).toEqual([1, 2, null, 20]);
    expect(pageWindow(10, 20)).toEqual([1, null, 9, 10, 11, null, 20]);
  });
});

describe('queryCustomers', () => {
  it('applies filter, sort and pagination in one call', () => {
    const result = queryCustomers(customers, {
      cluster: 2,
      sortBy: 'monetary',
      sortDir: 'desc',
      page: 1,
      pageSize: 1,
    });
    expect(result.total).toBe(2);
    expect(result.pageCount).toBe(2);
    expect(result.items[0]?.customerId).toBe(1001);
  });
});
