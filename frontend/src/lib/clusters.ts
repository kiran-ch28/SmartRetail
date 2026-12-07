import type { ClusterId, StabilityVerdict } from '../data/types';

/**
 * Cluster colours are presentation only. They are keyed by the Phase 6 cluster id and used
 * consistently across every chart and badge so a reader can follow one segment through the
 * application.
 */
export const CLUSTER_COLORS: Record<ClusterId, string> = {
  0: '#6366F1',
  1: '#F59E0B',
  2: '#10B981',
};

export const CLUSTER_SOFT_COLORS: Record<ClusterId, string> = {
  0: 'rgba(99, 102, 241, 0.12)',
  1: 'rgba(245, 158, 11, 0.14)',
  2: 'rgba(16, 185, 129, 0.12)',
};

export const SERIES_NEUTRAL = '#94A3B8';

export function clusterColor(cluster: number): string {
  return CLUSTER_COLORS[cluster as ClusterId] ?? SERIES_NEUTRAL;
}

export function clusterLabel(cluster: number): string {
  return `Cluster ${cluster}`;
}

export function verdictTone(
  verdict: StabilityVerdict,
): 'positive' | 'attention' | 'danger' | 'neutral' {
  switch (verdict) {
    case 'stable':
      return 'positive';
    case 'stable_with_failed_repetitions':
    case 'partially_stable':
      return 'attention';
    case 'unstable':
      return 'danger';
    default:
      return 'neutral';
  }
}
