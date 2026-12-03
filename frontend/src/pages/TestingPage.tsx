import { EngineDetailView } from "../components/engines/EngineDetailView";

export function TestingPage() {
  return (
    <EngineDetailView
      category="testing"
      title="Testing Analysis"
      subtitle="Automated test discovery and isolated subprocess execution reporting PASS, FAIL, SKIPPED, ERROR, durations, and measured coverage."
      safetyNote="Isolation guarantee: Discovered Python tests execute inside a disposable temporary directory with stripped environment variables (no Firebase, Gemini, or JWT secrets) and a strict timeout."
    />
  );
}
