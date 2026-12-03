import { EngineDetailView } from "../components/engines/EngineDetailView";

export function EfficiencyPage() {
  return (
    <EngineDetailView
      category="efficiency"
      title="Efficiency Analysis"
      subtitle="Quadratic loop detection, repeated regex compilation, async blocking I/O checks, footprint measurements, and run-to-run deltas."
    />
  );
}
