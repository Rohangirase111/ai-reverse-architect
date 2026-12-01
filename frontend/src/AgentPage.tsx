import { useState, type FormEvent, type ReactNode } from "react";
import { runAgentAnalysis, type AgentAnalysisResult } from "./agentApi";
import { ReportDownloads } from "./ReportDownloads";
import { SavedRuns } from "./SavedRuns";
import "./AgentPage.css";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="agent-section">
      <h3>{title}</h3>
      {children}
    </section>
  );
}

function EmptyNote({ text }: { text: string }) {
  return <p className="agent-empty">{text}</p>;
}

function LabelTag({ text }: { text: string }) {
  return <span className="agent-label">{text}</span>;
}

function WebsitePart({ website }: { website: AgentAnalysisResult["website"] }) {
  if (!website) {
    return <EmptyNote text="No website was given for this run." />;
  }
  if (website.status !== "done") {
    return <EmptyNote text={website.reason ?? "The website could not be read."} />;
  }
  const items = website.items ?? [];
  return (
    <>
      <p>{website.overview}</p>
      {items.length === 0 ? (
        <EmptyNote text="The website agent did not return any labelled items." />
      ) : (
        <ul className="agent-list">
          {items.map((item, index) => (
            <li key={index}>
              <LabelTag text={item.label} /> {item.claim}{" "}
              <span className="agent-source">Source: {item.source}</span>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function RepositoryPart({ repository }: { repository: AgentAnalysisResult["repository"] }) {
  if (!repository) {
    return <EmptyNote text="No GitHub repository was given for this run." />;
  }
  if (repository.status !== "done") {
    return <EmptyNote text={repository.reason ?? "The repository could not be read."} />;
  }
  const readingOrder = repository.reading_order ?? [];
  const fileGuide = repository.file_guide ?? [];
  const flow = repository.flow ?? [];
  const glossary = repository.glossary ?? [];
  const checklist = repository.beginner_checklist ?? [];
  return (
    <>
      <p>{repository.overview}</p>

      <h4>Reading order</h4>
      {readingOrder.length === 0 ? (
        <EmptyNote text="No reading order was returned." />
      ) : (
        <ol className="agent-list">
          {readingOrder.map((path, index) => (
            <li key={index}>
              <code>{path}</code>
            </li>
          ))}
        </ol>
      )}

      <h4>File guide</h4>
      {fileGuide.length === 0 ? (
        <EmptyNote text="No file explanations were returned." />
      ) : (
        <ul className="agent-list">
          {fileGuide.map((item, index) => (
            <li key={index}>
              <code>{item.path}</code> <LabelTag text={item.label} /> {item.explanation}
            </li>
          ))}
        </ul>
      )}

      <h4>How the code flows</h4>
      {flow.length === 0 ? (
        <EmptyNote text="No flow steps were returned." />
      ) : (
        <ol className="agent-list">
          {flow.map((step, index) => (
            <li key={index}>
              {step.step}{" "}
              {step.files.map((path) => (
                <code key={path}>{path} </code>
              ))}
            </li>
          ))}
        </ol>
      )}

      <h4>Glossary</h4>
      {glossary.length === 0 ? (
        <EmptyNote text="No terms were explained." />
      ) : (
        <dl className="agent-glossary">
          {glossary.map((term, index) => (
            <div key={index}>
              <dt>{term.term}</dt>
              <dd>{term.meaning}</dd>
            </div>
          ))}
        </dl>
      )}

      <h4>Beginner checklist</h4>
      {checklist.length === 0 ? (
        <EmptyNote text="No checklist was returned." />
      ) : (
        <ul className="agent-list">
          {checklist.map((step, index) => (
            <li key={index}>{step}</li>
          ))}
        </ul>
      )}
    </>
  );
}

function SecurityPart({ security }: { security: AgentAnalysisResult["security"] }) {
  if (!security) {
    return <EmptyNote text="The security reviewer did not run." />;
  }
  const concerns = security.concerns ?? [];
  const edgeCases = security.edge_cases ?? [];
  return (
    <>
      {security.disclaimer && <p className="agent-warning">{security.disclaimer}</p>}

      <h4>Potential concerns</h4>
      {concerns.length === 0 ? (
        <EmptyNote text="No potential concerns were listed from the text that was read." />
      ) : (
        <ul className="agent-list">
          {concerns.map((item, index) => (
            <li key={index}>
              <LabelTag text={item.label} /> <strong>{item.title}</strong>
              <div className="agent-source">Source: {item.source}</div>
              <div>{item.why_it_matters}</div>
              <div>Safe check: {item.beginner_action}</div>
            </li>
          ))}
        </ul>
      )}

      <h4>Edge cases</h4>
      {edgeCases.length === 0 ? (
        <EmptyNote text="No edge cases were listed." />
      ) : (
        <ul className="agent-list">
          {edgeCases.map((item, index) => (
            <li key={index}>
              <LabelTag text={item.label} /> <strong>{item.case}</strong>
              <div className="agent-source">Source: {item.source}</div>
              <div>{item.why_it_matters}</div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function ValidationPart({ validation }: { validation: AgentAnalysisResult["validation"] }) {
  if (!validation) {
    return <EmptyNote text="The validator did not run." />;
  }
  if (validation.error) {
    return <EmptyNote text={`The validator could not finish: ${validation.error}`} />;
  }
  return (
    <>
      <p>
        {validation.passed ? "All checks passed." : "Some checks failed. Read the problems below."}
        {validation.checks_run !== undefined && ` Checks run: ${validation.checks_run}.`}
      </p>
      {validation.problems.length > 0 && (
        <ul className="agent-list">
          {validation.problems.map((problem, index) => (
            <li key={index}>{problem}</li>
          ))}
        </ul>
      )}
    </>
  );
}

function AgentResults({ result }: { result: AgentAnalysisResult }) {
  return (
    <div className="agent-results">
      <Section title="Run summary">
        <p>
          Status: <strong>{result.status}</strong>. Provider: {result.provider.name}, model {result.provider.model}.
        </p>
      </Section>

      <Section title="Download report">
        <ReportDownloads result={result} />
      </Section>

      <Section title="Agent trace">
        {result.trace.length === 0 ? (
          <EmptyNote text="The trace is empty." />
        ) : (
          <ol className="agent-list">
            {result.trace.map((item, index) => (
              <li key={index}>
                <strong>{item.step}</strong> ({item.status}): {item.detail}
              </li>
            ))}
          </ol>
        )}
      </Section>

      <Section title="Website">
        <WebsitePart website={result.website} />
      </Section>

      <Section title="Repository">
        <RepositoryPart repository={result.repository} />
      </Section>

      <Section title="Architecture analysis">
        {result.analysis ? (
          <>
            <p>{result.analysis.summary}</p>
            {result.analysis.features.length > 0 && (
              <ul className="agent-list">
                {result.analysis.features.map((feature, index) => (
                  <li key={index}>{feature}</li>
                ))}
              </ul>
            )}
            {result.analysis.note && <p className="agent-source">{result.analysis.note}</p>}
          </>
        ) : (
          <EmptyNote text="The architecture analyst did not return a result." />
        )}
      </Section>

      <Section title="Security and edge cases">
        <SecurityPart security={result.security} />
      </Section>

      <Section title="Validation">
        <ValidationPart validation={result.validation} />
      </Section>
    </div>
  );
}

export function AgentPage() {
  const [appName, setAppName] = useState("");
  const [description, setDescription] = useState("");
  const [websiteUrl, setWebsiteUrl] = useState("");
  const [repoUrl, setRepoUrl] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [result, setResult] = useState<AgentAnalysisResult | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  function handleOpen(data: AgentAnalysisResult) {
    setErrorMessage("");
    setResult(data);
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
    setResult(null);
    try {
      const data = await runAgentAnalysis({
        appName: appName.trim(),
        description: description.trim(),
        websiteUrl,
        repoUrl,
      });
      setResult(data);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "The analysis could not be completed.");
    } finally {
      setIsRunning(false);
      setRefreshKey((value) => value + 1);
    }
  }

  return (
    <div className="agent-page">
      <header className="agent-header">
        <h2>Multi-agent analysis</h2>
        <p>
          Five AI agents read a public website and/or a public GitHub repository, then check each other's work.
          Each statement shows its label and its source.
        </p>
        <p className="agent-warning">
          Each run makes several Gemini calls and uses your quota. Only public content is read. Do not enter private
          or confidential material.
        </p>
      </header>

      <SavedRuns refreshKey={refreshKey} onOpen={handleOpen} />

      <form className="agent-form" onSubmit={handleSubmit}>
        <label>
          App name
          <input value={appName} onChange={(event) => setAppName(event.target.value)} maxLength={100} />
        </label>
        <label>
          Short description (optional)
          <textarea
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            maxLength={5000}
            rows={3}
          />
        </label>
        <label>
          Public website URL (optional)
          <input
            type="url"
            placeholder="https://example.com"
            value={websiteUrl}
            onChange={(event) => setWebsiteUrl(event.target.value)}
          />
        </label>
        <label>
          Public GitHub repository URL (optional)
          <input
            type="url"
            placeholder="https://github.com/owner/repo"
            value={repoUrl}
            onChange={(event) => setRepoUrl(event.target.value)}
          />
        </label>
        <button type="submit" disabled={isRunning}>
          {isRunning ? "Agents are running..." : "Run agents"}
        </button>
      </form>

      {errorMessage && <p className="agent-error" role="alert">{errorMessage}</p>}
      {isRunning && <p className="agent-running">Agents are running. This can take a minute or more.</p>}
      {result && <AgentResults result={result} />}
    </div>
  );
}