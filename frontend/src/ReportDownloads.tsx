import { useState } from "react";
import { Download } from "lucide-react";
import { getStoredToken } from "./api";
import type { AgentAnalysisResult } from "./agentApi";
import "./ReportDownloads.css";

const REPORT_API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

type ReportFormat = {
  label: string;
  path: "markdown" | "json" | "manifest";
  fileName: string;
};

const FORMATS: ReportFormat[] = [
  { label: "Markdown report", path: "markdown", fileName: "report.md" },
  { label: "JSON data", path: "json", fileName: "analysis.json" },
  { label: "Manifest", path: "manifest", fileName: "manifest.json" },
];

type ReportDownloadsProps = {
  result: AgentAnalysisResult;
};

export function ReportDownloads({ result }: ReportDownloadsProps) {
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string>("");

  async function download(format: ReportFormat) {
    const token = getStoredToken();
    if (!token) {
      setMessage("Please log in again to download the report.");
      return;
    }
    setBusy(format.path);
    setMessage("");
    try {
      const response = await fetch(`${REPORT_API_BASE_URL}/api/v1/agent-reports/${format.path}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(result),
      });
      if (!response.ok) {
        setMessage(`Download failed (HTTP ${response.status}). Check that you are logged in.`);
        return;
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = format.fileName;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setMessage("Download failed. Check that the backend is running.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <section className="report-downloads" aria-label="Download report">
      <h3>Download the report</h3>
      <p className="report-note">
        The report is formatted from this run. No new AI call is made.
      </p>
      <div className="report-buttons">
        {FORMATS.map((format) => (
          <button
            key={format.path}
            type="button"
            className="report-button"
            onClick={() => download(format)}
            disabled={busy !== null}
          >
            <Download size={16} aria-hidden="true" />
            {busy === format.path ? "Preparing..." : format.label}
          </button>
        ))}
      </div>
      {message && <p className="report-message" role="alert">{message}</p>}
    </section>
  );
}