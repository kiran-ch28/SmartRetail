import { lazy } from 'react';
import { Route, Routes } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';

/** Route-level code splitting keeps the initial shell light; fixtures load on first use. */
const OverviewPage = lazy(() =>
  import('./pages/OverviewPage').then((module) => ({ default: module.OverviewPage })),
);
const SegmentsPage = lazy(() =>
  import('./pages/SegmentsPage').then((module) => ({ default: module.SegmentsPage })),
);
const SegmentDetailPage = lazy(() =>
  import('./pages/SegmentDetailPage').then((module) => ({ default: module.SegmentDetailPage })),
);
const CustomersPage = lazy(() =>
  import('./pages/CustomersPage').then((module) => ({ default: module.CustomersPage })),
);
const StabilityPage = lazy(() =>
  import('./pages/StabilityPage').then((module) => ({ default: module.StabilityPage })),
);
const InsightsPage = lazy(() =>
  import('./pages/InsightsPage').then((module) => ({ default: module.InsightsPage })),
);
const MethodologyPage = lazy(() =>
  import('./pages/MethodologyPage').then((module) => ({ default: module.MethodologyPage })),
);
const AboutPage = lazy(() =>
  import('./pages/AboutPage').then((module) => ({ default: module.AboutPage })),
);
const NotFoundPage = lazy(() =>
  import('./pages/NotFoundPage').then((module) => ({ default: module.NotFoundPage })),
);

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<OverviewPage />} />
        <Route path="segments" element={<SegmentsPage />} />
        <Route path="segments/:cluster" element={<SegmentDetailPage />} />
        <Route path="customers" element={<CustomersPage />} />
        <Route path="stability" element={<StabilityPage />} />
        <Route path="insights" element={<InsightsPage />} />
        <Route path="methodology" element={<MethodologyPage />} />
        <Route path="about" element={<AboutPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
