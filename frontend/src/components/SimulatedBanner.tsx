/** Shown whenever ModelInfo.simulated is true. Simulated AI must never pass as real. */
export function SimulatedBanner() {
  return (
    <div role="note" className="rounded-lg border border-marigold bg-marigold/15 px-4 py-2 text-sm text-marigold-ink">
      <strong>Simulated output.</strong> This result is produced by demo data, not by a validated
      AI analysis. Do not treat it as a real finding.
    </div>
  );
}
