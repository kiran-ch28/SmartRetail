import type {
  Customer,
  CustomerPage,
  CustomerQuery,
  DashboardSummary,
  DataProvider,
  DatasetMeta,
  Insight,
  MethodologyData,
  Segment,
  StabilityBundle,
} from './types';

/**
 * Future API provider for Phase 8.
 *
 * It implements the same `DataProvider` interface as the local provider, so switching to the
 * backend is a configuration change (`VITE_DATA_SOURCE=api`) rather than a UI rewrite. The
 * backend does not exist yet; this file documents and types the expected REST contract but
 * is never selected by default.
 *
 * Expected contract (all read-only GET, JSON bodies matching ./types.ts):
 *   GET /meta
 *   GET /dashboard
 *   GET /segments
 *   GET /segments/:cluster
 *   GET /customers?search=&cluster=&sortBy=&sortDir=&page=&pageSize=
 *   GET /customers/:customerId
 *   GET /stability
 *   GET /insights
 *   GET /methodology
 */

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function getJson<T>(baseUrl: string, path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${baseUrl}${path}`, {
    headers: { Accept: 'application/json' },
    signal,
  });
  if (!response.ok) {
    throw new ApiError(`Request failed with status ${response.status}.`, response.status);
  }
  return (await response.json()) as T;
}

export function createApiProvider(baseUrl: string): DataProvider {
  const root = baseUrl.replace(/\/$/, '');

  const customerQuery = (query: CustomerQuery): string => {
    const params = new URLSearchParams();
    if (query.search) params.set('search', query.search);
    if (query.cluster !== null && query.cluster !== undefined) {
      params.set('cluster', String(query.cluster));
    }
    params.set('sortBy', query.sortBy ?? 'customerId');
    params.set('sortDir', query.sortDir ?? 'asc');
    params.set('page', String(query.page ?? 1));
    params.set('pageSize', String(query.pageSize ?? 25));
    return params.toString();
  };

  return {
    getMeta: () => getJson<DatasetMeta>(root, '/meta'),
    getDashboardSummary: () => getJson<DashboardSummary>(root, '/dashboard'),
    getSegments: () => getJson<Segment[]>(root, '/segments'),
    async getSegment(cluster) {
      try {
        return await getJson<Segment>(root, `/segments/${cluster}`);
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return null;
        throw error;
      }
    },
    getCustomers: (query) =>
      getJson<CustomerPage>(root, `/customers?${customerQuery(query)}`),
    async getCustomer(customerId) {
      try {
        return await getJson<Customer>(root, `/customers/${customerId}`);
      } catch (error) {
        if (error instanceof ApiError && error.status === 404) return null;
        throw error;
      }
    },
    getStability: () => getJson<StabilityBundle>(root, '/stability'),
    getInsights: () => getJson<Insight[]>(root, '/insights'),
    getMethodology: () => getJson<MethodologyData>(root, '/methodology'),
  };
}
