import type { DataProvider } from './types';
import { createApiProvider } from './apiProvider';
import { localProvider } from './localProvider';

/**
 * Single entry point for data access. Components import `dataProvider`; they never import
 * fixtures, parse CSV, or choose a transport.
 *
 * Phase 9 ships in local-demo mode. Phase 8 can switch the source with:
 *   VITE_DATA_SOURCE=api
 *   VITE_API_BASE_URL=https://…/api/v1
 */
const requestedSource = import.meta.env.VITE_DATA_SOURCE ?? 'local';

export const dataSource: 'local' | 'api' = requestedSource === 'api' ? 'api' : 'local';

export const dataProvider: DataProvider =
  dataSource === 'api'
    ? createApiProvider(import.meta.env.VITE_API_BASE_URL ?? '/api/v1')
    : localProvider;

export const isLocalDemo = dataSource === 'local';
