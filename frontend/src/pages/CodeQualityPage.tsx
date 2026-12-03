import { EngineDetailView } from "../components/engines/EngineDetailView";

export function CodeQualityPage() {
  return (
    <EngineDetailView
      category="code_quality"
      title="Code Quality Analysis"
      subtitle="Language & framework detection, AST syntax validation, cyclomatic complexity, maintainability, and duplicate block detection."
    />
  );
}
