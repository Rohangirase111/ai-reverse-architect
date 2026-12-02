import { useEffect, useState } from "react";
import "./ReportUi.css";
import "./ReportPage.css";
import { fetchSavedRuns } from "./agentApi";
import type { SavedRunSummary } from "./agentApi";
import { EmptyNote } from "./ReportParts";

type DashboardPageProps = {
  refreshKey: number;
  onNewReport: () => void;
  onOpenRun: (runId: number) => void;
  onSignOut: () => void;
};

const COMPLETE_STATUSES = ["complete", "complete_with_problems"];
const RECENT_LIMIT = 10;

function statusText(status: string): string {
  switch (status) {
    case "complete":
      return "Complete";
    case "complete_with_problems":
      return "Complete, with problems";
    case "insufficient_evidence":
      return "Not enough public text was read";
    case "failed":
      return "Failed";
    default:
      return status;
  }
}

function formatTime(unixSeconds: number): string {
  return new Date(unixSeconds * 1000).toLocaleString();
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <section className="ra-card">
      <p className="ra-muted">{label}</p>
      <p className="ra-stat">{value}</p>
    </section>
  );
}

// The signed-in home page. Every number comes from the saved runs in the database.
export function DashboardPage({ refreshKey, onNewReport, onOpenRun, onSignOut }: DashboardPageProps) {
  const [runs, setRuns] = useState<SavedRunSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");

  useEffect(() => {
    let active = true;
    fetchSavedRuns()
      .then((data) => {
        if (active) {
          setRuns(data);
          setErrorMessage("");
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setErrorMessage(error instanceof Error ? error.message : "Could not load your reports.");
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [refreshKey]);

  const completeCount = runs.filter((run) => COMPLETE_STATUSES.includes(run.status)).length;
  const failedCount = runs.filter((run) => run.status === "failed").length;
  const recent = [...runs].sort((a, b) => b.created_at - a.created_at).slice(0, RECENT_LIMIT);

  return (
    <main className="ra-page">
      <div className="ra-wrap">
        <header className="ra-top">
          <span className="ra-brand">AI Reverse Architect</span>
          <div className="ra-actions">
            <button type="button" className="ra-primary" onClick={onNewReport}>
              New report
            </button>
            <button type="button" className="ra-ghost" onClick={onSignOut}>
              Sign out
            </button>
          </div>
        </header>

        <div className="ra-grid">
          <StatCard label="Reports saved" value={runs.length} />
          <StatCard label="Complete" value={completeCount} />
          <StatCard label="Failed" value={failedCount} />
        </div>

        <section className="ra-card">
          <h2>Saved reports</h2>
          {loading && <p className="ra-muted">Loading your reports...</p>}
          {errorMessage && (
            <p className="ra-warning" role="alert">
              {errorMessage}
            </p>
          )}
          {!loading && !errorMessage && runs.length === 0 && (
            <EmptyNote>No reports yet. Click New report to make your first one.</EmptyNote>
          )}
          {recent.length > 0 && (
            <ul className="ra-list">
              {recent.map((run) => (
                <li key={run.id} className="ra-run-row">
                  <strong>{run.app_name}</strong>{" "}
                  <span className="ra-muted">
                    {statusText(run.status)}, {formatTime(run.created_at)}
                  </span>{" "}
                  {run.status === "failed" ? (
                    <span className="ra-muted">Failed. Nothing to open.</span>
                  ) : (
                    <button type="button" className="ra-ghost" onClick={() => onOpenRun(run.id)}>
                      Open
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
          <p className="ra-muted">
            Reports are saved for your account only. Each account has a daily run limit.
          </p>
        </section>
      </div>
    </main>
  );
}