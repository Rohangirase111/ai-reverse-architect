import { useEffect, useState } from "react";
import { getStoredToken } from "./api";
import type { AgentAnalysisResult } from "./agentApi";

const SAVED_RUNS_API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

type SavedRunSummary = {
  id: number;
  app_name: string;
  status: string;
  created_at: number;
};

type SavedRunsProps = {
  refreshKey: number;
  onOpen: (result: AgentAnalysisResult) => void;
};

function authHeaders(): HeadersInit {
  return { Authorization: `Bearer ${getStoredToken() || ""}` };
}

function formatTime(unixSeconds: number): string {
  return new Date(unixSeconds * 1000).toLocaleString();
}

export function SavedRuns({ refreshKey, onOpen }: SavedRunsProps) {
  const [runs, setRuns] = useState<SavedRunSummary[]>([]);
  const [message, setMessage] = useState("");
  const [openingId, setOpeningId] = useState<number | null>(null);

  useEffect(() => {
    let active = true;
    fetch(`${SAVED_RUNS_API_BASE_URL}/api/v1/agent-runs`, { headers: authHeaders() })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`Could not load saved runs (HTTP ${response.status}).`);
        }
        return (await response.json()) as SavedRunSummary[];
      })
      .then((data) => {
        if (active) {
          setRuns(data);
          setMessage("");
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setMessage(error instanceof Error ? error.message : "Could not load saved runs.");
        }
      });
    return () => {
      active = false;
    };
  }, [refreshKey]);

  async function openRun(run: SavedRunSummary) {
    setOpeningId(run.id);
    setMessage("");
    try {
      const response = await fetch(`${SAVED_RUNS_API_BASE_URL}/api/v1/agent-runs/${run.id}`, {
        headers: authHeaders(),
      });
      if (!response.ok) {
        throw new Error(`Could not open that run (HTTP ${response.status}).`);
      }
      const data = (await response.json()) as AgentAnalysisResult;
      onOpen(data);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not open that run.");
    } finally {
      setOpeningId(null);
    }
  }

  return (
    <section className="agent-section">
      <h3>Your saved runs</h3>
      <p className="agent-source">
        Runs are saved for your account only. A daily limit applies to new runs.
      </p>
      {message && <p className="agent-error" role="alert">{message}</p>}
      {runs.length === 0 ? (
        <p className="agent-empty">No saved runs yet.</p>
      ) : (
        <ul className="agent-list">
          {runs.map((run) => (
            <li key={run.id}>
              <strong>{run.app_name}</strong> ({run.status}) {formatTime(run.created_at)}{" "}
              {run.status === "failed" ? (
                <span className="agent-source">Failed run. Nothing to open.</span>
              ) : (
                <button type="button" onClick={() => openRun(run)} disabled={openingId !== null}>
                  {openingId === run.id ? "Opening..." : "Open"}
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}