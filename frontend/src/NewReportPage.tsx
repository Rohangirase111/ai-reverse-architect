import { useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import "./ReportUi.css";
import "./ReportPage.css";
import {
  ALLOWED_SCREENSHOT_TYPES,
  MAX_SCREENSHOTS,
  MAX_SCREENSHOT_BYTES,
  runAgentAnalysisForm,
} from "./agentApi";
import type { AgentAnalysisResult } from "./agentApi";

// The agents in the order the workflow runs them. The steps run on the server,
// so this page cannot show each one live yet.
const AGENT_STEPS = [
  "Website Analysis Agent",
  "Repository and Code Analysis Agent",
  "Evidence Reconciliation and Architecture Agent",
  "Users and Journeys Analyst",
  "Security and Edge-Case Reviewer",
  "Independent Validation and Critic",
];

type NewReportPageProps = {
  onBack: () => void;
  onDone: (result: AgentAnalysisResult) => void;
};

export function NewReportPage({ onBack, onDone }: NewReportPageProps) {
  const [appName, setAppName] = useState("");
  const [description, setDescription] = useState("");
  const [websiteUrl, setWebsiteUrl] = useState("");
  const [repoUrl, setRepoUrl] = useState("");
  const [screenshots, setScreenshots] = useState<File[]>([]);
  const [fileMessage, setFileMessage] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  function handleFiles(event: ChangeEvent<HTMLInputElement>) {
    const list = event.target.files;
    const picked: File[] = list ? Array.from(list) : [];
    const accepted: File[] = [];
    const notes: string[] = [];
    for (const file of picked) {
      if (!ALLOWED_SCREENSHOT_TYPES.includes(file.type)) {
        notes.push(`${file.name} was skipped. Use PNG, JPEG or WebP.`);
      } else if (file.size > MAX_SCREENSHOT_BYTES) {
        notes.push(`${file.name} was skipped. It is larger than 5 MB.`);
      } else {
        accepted.push(file);
      }
    }
    if (accepted.length > MAX_SCREENSHOTS) {
      notes.push(`Only the first ${MAX_SCREENSHOTS} screenshots are used.`);
    }
    setScreenshots(accepted.slice(0, MAX_SCREENSHOTS));
    setFileMessage(notes.join(" "));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage("");
    if (!appName.trim()) {
      setErrorMessage("Enter an app name.");
      return;
    }
    if (!websiteUrl.trim() && !repoUrl.trim()) {
      setErrorMessage("Enter a website URL, a GitHub repository URL, or both.");
      return;
    }
    setIsRunning(true);
    try {
      const result = await runAgentAnalysisForm({
        appName: appName.trim(),
        description: description.trim(),
        websiteUrl,
        repoUrl,
        screenshots,
      });
      onDone(result);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "The run failed.");
    } finally {
      setIsRunning(false);
    }
  }

  return (
    <main className="ra-page">
      <div className="ra-wrap">
        <header className="ra-top">
          <button type="button" className="ra-ghost" onClick={onBack} disabled={isRunning}>
            Back to dashboard
          </button>
        </header>

        <h1 className="ra-report-title">New report</h1>

        <div className="ra-card">
          <p className="ra-muted">
            Each run makes several Gemini calls and uses your daily run limit. Failed runs count too.
            Only public content is read. Do not enter private or confidential material. Public text and
            screenshots you send may be processed by Google Gemini.
          </p>
        </div>

        <form className="ra-card" onSubmit={handleSubmit}>
          <label className="ra-field">
            <span>App name</span>
            <input
              value={appName}
              maxLength={100}
              disabled={isRunning}
              onChange={(event) => setAppName(event.target.value)}
            />
          </label>

          <label className="ra-field">
            <span>Short description (optional)</span>
            <textarea
              value={description}
              maxLength={5000}
              rows={3}
              disabled={isRunning}
              onChange={(event) => setDescription(event.target.value)}
            />
          </label>

          <label className="ra-field">
            <span>Public website URL (optional)</span>
            <input
              value={websiteUrl}
              maxLength={2000}
              disabled={isRunning}
              onChange={(event) => setWebsiteUrl(event.target.value)}
            />
          </label>

          <label className="ra-field">
            <span>Public GitHub repository URL (optional)</span>
            <input
              value={repoUrl}
              maxLength={2000}
              disabled={isRunning}
              onChange={(event) => setRepoUrl(event.target.value)}
            />
          </label>

          <label className="ra-field">
            <span>Screenshots (optional, up to {MAX_SCREENSHOTS}, PNG, JPEG or WebP, 5 MB each)</span>
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp"
              multiple
              disabled={isRunning}
              onChange={handleFiles}
            />
          </label>
          <p className="ra-hint">
            {screenshots.length} of {MAX_SCREENSHOTS} selected.
          </p>
          {fileMessage && <p className="ra-warning">{fileMessage}</p>}

          {errorMessage && (
            <p className="ra-warning" role="alert">
              {errorMessage}
            </p>
          )}

          <button type="submit" className="ra-primary" disabled={isRunning}>
            {isRunning ? "Generating..." : "Generate"}
          </button>
        </form>

        {isRunning && (
          <section className="ra-card">
            <h2>Agents</h2>
            <p className="ra-muted">
              The run can take a minute or more. This list shows the agents in order. It is not live
              progress yet, because the page updates when the whole run finishes.
            </p>
            <ol className="ra-list">
              {AGENT_STEPS.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
          </section>
        )}
      </div>
    </main>
  );
}