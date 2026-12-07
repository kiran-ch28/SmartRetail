import { Link } from 'react-router-dom';
import { EmptyState } from '../components/ui/AsyncStates';
import { PageHeader } from '../components/ui/PageHeader';

export function NotFoundPage() {
  return (
    <>
      <PageHeader
        title="Page not found"
        description="The address does not match any view in this dashboard."
      />
      <div className="card">
        <EmptyState
          title="Nothing here"
          description="The page may have moved, or the link may be incomplete. Use the navigation to return to a known view."
          action={
            <Link to="/" className="btn btn-primary">
              Back to overview
            </Link>
          }
        />
      </div>
    </>
  );
}
