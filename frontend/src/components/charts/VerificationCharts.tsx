import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { VerificationResultRecord, VerificationRunRecord } from "../../types";

export function EngineBreakdownChart({ results }: { results: VerificationResultRecord[] }) {
  const data = results.map((r) => ({
    engine: r.category.replace("_", " "),
    Passed: r.passed_count,
    Failed: r.failed_count + r.error_count,
    Skipped: r.skipped_count,
  }));

  if (data.length === 0) return null;

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 16, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="engine" tick={{ fontSize: 12, fill: "#334155" }} />
          <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#334155" }} />
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="Passed" fill="#059669" radius={[4, 4, 0, 0]} />
          <Bar dataKey="Failed" fill="#e11d48" radius={[4, 4, 0, 0]} />
          <Bar dataKey="Skipped" fill="#94a3b8" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function VerificationTrendChart({ runs }: { runs: VerificationRunRecord[] }) {
  const completed = [...runs]
    .filter((r) => r.state === "completed")
    .reverse()
    .map((r) => ({
      label: r.run_label.slice(0, 16),
      Passed: r.passed_checks,
      Failed: r.failed_checks + r.error_checks,
      CoveragePct: r.requirement_coverage_pct,
    }));

  if (completed.length === 0) return null;

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={completed} margin={{ top: 8, right: 16, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="label" tick={{ fontSize: 12, fill: "#334155" }} />
          <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#334155" }} />
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="Passed" fill="#1d4ed8" radius={[4, 4, 0, 0]} />
          <Bar dataKey="Failed" fill="#e11d48" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
