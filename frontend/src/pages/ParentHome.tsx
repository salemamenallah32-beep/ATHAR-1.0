import { Card } from "../components/EvidenceBadge";

/** Parent view is deliberately minimal: status and, later, the approved roadmap only. */
export function ParentHome() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Your child</h1>
      <Card>
        <h2 className="font-semibold">Registration status</h2>
        <p className="mt-1 text-muted">
          Your request is <strong className="text-navy">pending</strong>. The school needs to confirm your
          relationship to your child before the profile is activated.
        </p>
      </Card>
      <Card>
        <h2 className="font-semibold">Support roadmap</h2>
        <p className="mt-1 text-muted">
          Nothing to show yet. A roadmap appears here only after a professional has reviewed and approved it.
        </p>
      </Card>
    </div>
  );
}
