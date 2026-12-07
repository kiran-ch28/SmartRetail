import type { IconName } from '../ui/Icon';

export interface NavItem {
  label: string;
  path: string;
  icon: IconName;
  description: string;
  group: 'Analytics' | 'Project';
}

export const NAV_ITEMS: NavItem[] = [
  {
    label: 'Overview',
    path: '/',
    icon: 'overview',
    description: 'Portfolio KPIs, segment distribution and the stability headline.',
    group: 'Analytics',
  },
  {
    label: 'Customer Segments',
    path: '/segments',
    icon: 'segments',
    description: 'Measured RFM profiles for the three selected segments.',
    group: 'Analytics',
  },
  {
    label: 'Customer Explorer',
    path: '/customers',
    icon: 'customers',
    description: 'Search, filter and inspect customer-level RFM records.',
    group: 'Analytics',
  },
  {
    label: 'Stability Analysis',
    path: '/stability',
    icon: 'stability',
    description: 'Agreement across seeds, resamples and activity bands.',
    group: 'Analytics',
  },
  {
    label: 'Business Insights',
    path: '/insights',
    icon: 'insights',
    description: 'Traceable readings of the measured segment profiles.',
    group: 'Analytics',
  },
  {
    label: 'Methodology',
    path: '/methodology',
    icon: 'methodology',
    description: 'The implemented workflow, parameters and limitations.',
    group: 'Project',
  },
  {
    label: 'About Project',
    path: '/about',
    icon: 'about',
    description: 'Objective, dataset, technology and implementation status.',
    group: 'Project',
  },
];

export interface Breadcrumb {
  section: string;
  title: string;
  crumbs: string[];
}

export function breadcrumbFor(pathname: string): Breadcrumb {
  if (pathname.startsWith('/segments/')) {
    const cluster = pathname.split('/')[2] ?? '';
    return {
      section: 'Customer Segments',
      title: `Segment detail · Cluster ${cluster}`,
      crumbs: ['Customer Segments', `Cluster ${cluster}`],
    };
  }
  const item = [...NAV_ITEMS]
    .sort((left, right) => right.path.length - left.path.length)
    .find((candidate) =>
      candidate.path === '/' ? pathname === '/' : pathname.startsWith(candidate.path),
    );
  if (!item) {
    return { section: 'Not found', title: 'Page not found', crumbs: ['Not found'] };
  }
  return { section: item.label, title: item.label, crumbs: [item.label] };
}
