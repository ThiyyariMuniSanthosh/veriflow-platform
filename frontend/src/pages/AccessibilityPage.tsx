import { EngineDetailView } from "../components/engines/EngineDetailView";

export function AccessibilityPage() {
  return (
    <EngineDetailView
      category="accessibility"
      title="Accessibility Analysis"
      subtitle="Semantic HTML & ARIA checks, form control labels, keyboard navigation semantics, WCAG 2.1 AA contrast math, and authorized live axe-core audits."
    />
  );
}
