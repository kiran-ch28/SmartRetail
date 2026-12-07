import { Link } from 'react-router-dom';
import type { Segment } from '../../data/types';
import { dataProvider } from '../../data/provider';
import { useAsync } from '../../hooks/useAsync';
import { clusterColor } from '../../lib/clusters';
import {
  formatCurrency,
  formatDate,
  formatDecimal,
  formatInteger,
  pluralise,
} from '../../lib/format';
import { Drawer } from '../ui/Drawer';
import { EmptyState, ErrorState, LoadingState } from '../ui/AsyncStates';
import { Stat, StatGrid } from '../ui/Stat';
import { Badge } from '../ui/Badge';

interface CustomerDrawerProps {
  customerId: number | null;
  segments: Segment[];
  onClose: () => void;
}

export function CustomerDrawer({ customerId, segments, onClose }: CustomerDrawerProps) {
  const { data, status, error, reload } = useAsync(
    () => (customerId === null ? Promise.resolve(null) : dataProvider.getCustomer(customerId)),
    `customer:${customerId ?? 'none'}`,
  );

  const segment = data ? segments.find((entry) => entry.cluster === data.cluster) : undefined;

  return (
    <Drawer
      open={customerId !== null}
      title={customerId === null ? 'Customer' : `Customer ${customerId}`}
      subtitle={data ? data.segment : 'Loading customer record…'}
      onClose={onClose}
    >
      {status === 'loading' && <LoadingState label="Loading customer record…" />}

      {status === 'error' && (
        <ErrorState
          title="Customer record unavailable"
          message={error?.message ?? 'The record could not be loaded.'}
          onRetry={reload}
        />
      )}

      {status === 'success' && !data && (
        <EmptyState
          title="Customer not found"
          description="No record with this identifier exists in the Phase 6 assignments."
        />
      )}

      {data && (
        <div className="space-y-5">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span
                className="h-2.5 w-2.5 rounded-sm"
                style={{ backgroundColor: clusterColor(data.cluster) }}
                aria-hidden="true"
              />
              <Badge tone="brand">Cluster {data.cluster}</Badge>
              <span className="text-xs font-medium text-ink">{data.segment}</span>
            </div>
            <p className="mt-2 text-[0.7rem] leading-relaxed text-muted">
              Values below are the original RFM measurements in their natural units. They are not
              the transformed or scaled model features.
            </p>
          </div>

          <StatGrid>
            <Stat label="Recency" value={`${formatInteger(data.recencyDays)} days`} hint="Since last purchase" />
            <Stat
              label="Frequency"
              value={`${formatInteger(data.frequency)} ${pluralise(data.frequency, 'invoice')}`}
              hint="Distinct purchase occasions"
            />
            <Stat label="Monetary" value={formatCurrency(data.monetary)} hint="Total customer revenue" />
            <Stat
              label="Line items"
              value={`${formatInteger(data.lineItems)} ${pluralise(data.lineItems, 'row')}`}
              hint="Retained transaction rows"
            />
          </StatGrid>

          <div>
            <h3 className="text-[0.68rem] font-semibold uppercase tracking-[0.07em] text-muted">
              Purchase window
            </h3>
            <dl className="mt-2 space-y-1.5 text-xs">
              <div className="flex justify-between gap-3 border-b border-line pb-1.5">
                <dt className="text-muted">First purchase</dt>
                <dd className="font-medium text-ink-2">{formatDate(data.firstPurchaseDate)}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted">Last purchase</dt>
                <dd className="font-medium text-ink-2">{formatDate(data.lastPurchaseDate)}</dd>
              </div>
            </dl>
          </div>

          {segment && (
            <div className="rounded-lg border border-line bg-surface-2 p-3.5">
              <h3 className="text-[0.68rem] font-semibold uppercase tracking-[0.07em] text-muted">
                Segment reference means
              </h3>
              <dl className="mt-2 space-y-1 text-xs">
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Recency</dt>
                  <dd className="tabular-nums text-ink-2">
                    {formatInteger(segment.recency.mean)} days
                  </dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Frequency</dt>
                  <dd className="tabular-nums text-ink-2">
                    {formatDecimal(segment.frequency.mean, 2)} invoices
                  </dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-muted">Monetary</dt>
                  <dd className="tabular-nums text-ink-2">
                    {formatCurrency(segment.monetary.mean)}
                  </dd>
                </div>
              </dl>
              <Link
                to={`/segments/${segment.cluster}`}
                className="mt-3 inline-flex text-[0.7rem] font-medium text-brand hover:underline"
                onClick={onClose}
              >
                Open segment profile
              </Link>
            </div>
          )}

          <p className="text-[0.66rem] leading-relaxed text-muted">
            Customer identifiers are the dataset’s numeric keys. No names, addresses, emails or
            payment details exist in the analytical outputs.
          </p>
        </div>
      )}
    </Drawer>
  );
}
