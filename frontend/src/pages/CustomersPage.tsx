import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { CustomerDrawer } from '../components/customers/CustomerDrawer';
import { CustomerFilters } from '../components/customers/CustomerFilters';
import { CustomerTable } from '../components/customers/CustomerTable';
import { Badge } from '../components/ui/Badge';
import { EmptyState, ErrorState } from '../components/ui/AsyncStates';
import { PageHeader } from '../components/ui/PageHeader';
import { Pagination } from '../components/ui/Pagination';
import { dataProvider, isLocalDemo } from '../data/provider';
import type { ClusterId, Customer, CustomerSortKey, SortDirection } from '../data/types';
import { useAsync } from '../hooks/useAsync';
import { DEFAULT_PAGE_SIZE } from '../lib/customers';

function parseCluster(value: string | null): ClusterId | null {
  if (value === '0') return 0;
  if (value === '1') return 1;
  if (value === '2') return 2;
  return null;
}

export function CustomersPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const cluster = parseCluster(searchParams.get('cluster'));

  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState<CustomerSortKey>('customerId');
  const [sortDir, setSortDir] = useState<SortDirection>('asc');
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const segmentsResult = useAsync(() => dataProvider.getSegments(), 'customer-segments');
  const query = { search, cluster, sortBy, sortDir, page, pageSize: DEFAULT_PAGE_SIZE };
  const customersResult = useAsync(
    () => dataProvider.getCustomers(query),
    JSON.stringify(query),
  );

  const setCluster = (next: ClusterId | null) => {
    const params = new URLSearchParams(searchParams);
    if (next === null) params.delete('cluster');
    else params.set('cluster', String(next));
    setSearchParams(params, { replace: true });
    setPage(1);
  };

  const handleSort = (key: CustomerSortKey) => {
    if (key === sortBy) {
      setSortDir((current) => (current === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(key);
      setSortDir(key === 'recency' ? 'asc' : 'desc');
    }
    setPage(1);
  };

  const reset = () => {
    setSearch('');
    setCluster(null);
    setSortBy('customerId');
    setSortDir('asc');
    setPage(1);
  };

  const activeFilters =
    (search ? 1 : 0) +
    (cluster !== null ? 1 : 0) +
    (sortBy !== 'customerId' || sortDir !== 'asc' ? 1 : 0);

  const pageData = customersResult.data;

  return (
    <>
      <PageHeader
        title="Customer explorer"
        description="Browse the customer-level RFM records behind the segments. Values are the original measurements, not transformed model features or model internals."
        meta={
          <>
            <Badge tone="neutral">Original RFM units</Badge>
            <Badge tone="brand">Search · filter · sort</Badge>
          </>
        }
      />

      {customersResult.status === 'error' && (
        <div className="mb-4">
          <ErrorState
            title="Customer records unavailable"
            message={customersResult.error?.message ?? 'The customer table could not be loaded.'}
            onRetry={customersResult.reload}
          />
        </div>
      )}

      <section className="card overflow-hidden" aria-busy={customersResult.status === 'loading'}>
        <CustomerFilters
          search={search}
          cluster={cluster}
          sortBy={sortBy}
          sortDir={sortDir}
          segments={segmentsResult.data ?? []}
          total={pageData?.total ?? 0}
          activeFilters={activeFilters}
          onSearch={(value) => {
            setSearch(value);
            setPage(1);
          }}
          onCluster={setCluster}
          onSortBy={(value) => {
            setSortBy(value);
            setSortDir(value === 'recency' ? 'asc' : 'desc');
            setPage(1);
          }}
          onSortDir={(value) => {
            setSortDir(value);
            setPage(1);
          }}
          onReset={reset}
        />

        {customersResult.status !== 'error' &&
          (pageData && pageData.total === 0 && customersResult.status === 'success' ? (
            <EmptyState
              title="No customers match these filters"
              description="Try a different Customer ID or segment. Customer IDs are numeric, for example 12346."
              action={
                <button type="button" className="btn btn-ghost" onClick={reset}>
                  Clear filters
                </button>
              }
            />
          ) : (
            <CustomerTable
              page={pageData}
              loading={customersResult.status === 'loading'}
              sortBy={sortBy}
              sortDir={sortDir}
              onSort={handleSort}
              onSelect={(customer: Customer) => setSelectedId(customer.customerId)}
            />
          ))}

        {pageData && pageData.total > 0 && (
          <Pagination
            page={pageData.page}
            pageCount={pageData.pageCount}
            total={pageData.total}
            pageSize={pageData.pageSize}
            onPageChange={setPage}
          />
        )}
      </section>

      <p className="mt-3 text-[0.68rem] leading-relaxed text-muted">
        One row per customer. Recency is measured against the reference date; Frequency counts
        distinct invoices; Monetary sums retained line amounts. Search matches the numeric
        Customer ID or the descriptive segment name.{' '}
        {isLocalDemo
          ? 'Records are served from local fixtures generated from the Phase 6 outputs.'
          : 'Records are served by the read-only Phase 8 API from the Phase 6 outputs.'}
      </p>

      <CustomerDrawer
        customerId={selectedId}
        segments={segmentsResult.data ?? []}
        onClose={() => setSelectedId(null)}
      />
    </>
  );
}
