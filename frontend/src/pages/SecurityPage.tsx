import { EngineDetailView } from "../components/engines/EngineDetailView";

export function SecurityPage() {
  return (
    <EngineDetailView
      category="security"
      title="Security Analysis"
      subtitle="Exposed secret detection with automatic redaction, dependency vulnerability advisories, unsafe configuration checks, and static SAST."
      safetyNote="Security guarantee: Uploaded source code is inspected via static AST and pattern scanners only—never executed in the API server process, and detected secrets are masked automatically."
    />
  );
}
