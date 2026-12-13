import { useState } from "react";
import type { ReactNode } from "react";
import "./ReportUi.css";
import "./ReportPage.css";
import { Card, EmptyNote, LabelTag } from "./ReportParts";
import { DiagramView } from "./DiagramView";
import {
  generatedOf,
  renderBuildGuide,
  renderEndpointList,
  renderTableSummary,
} from "./GeneratedSections";
import { downloadAgentReport } from "./agentApi";
import type { AgentAnalysisResult, ReportFormat } from "./agentApi";

type ReportPageProps = {
  result: AgentAnalysisResult;
  onBack: () => void;
};

type SectionDef = {
  title: string;
  render: (result: AgentAnalysisResult) => ReactNode;
};

type LabelledLine = {
  text: string;
  label: string;
  source: string;
};

const FORMATS: { format: ReportFormat; label: string }[] = [
  { format: "markdown", label: "Download Markdown" },
  { format: "json", label: "Download JSON" },
  { format: "manifest", label: "Download manifest" },
];

// A list of statements, each with its label and its source.
function LabelledLines({ lines }: { lines: LabelledLine[] }) {
  return (
    <ul className="ra-list">
      {lines.map((line, index) => (
        <li key={index}>
          {line.text} <LabelTag label={line.label} />
          <div className="ra-muted">Source: {line.source}</div>
        </li>
      ))}
    </ul>
  );
}

function ProblemList({ problems }: { problems: string[] }) {
  if (problems.length === 0) {
    return null;
  }
  return (
    <ul className="ra-list">
      {problems.map((problem, index) => (
        <li key={index} className="ra-muted">
          {problem}
        </li>
      ))}
    </ul>
  );
}

// Turns evidence IDs into the source names the model cited.
function sourcesFor(result: AgentAnalysisResult, evidenceIds: string[] | undefined): string {
  if (!evidenceIds || evidenceIds.length === 0) {
    return "no source linked by the model";
  }
  const evidence = result.analysis?.application_model?.evidence ?? [];
  return evidenceIds
    .map((id) => {
      const found = evidence.find((item) => item.evidence_id === id);
      return found ? found.source_reference : `${id} (not in the evidence list)`;
    })
    .join("; ");
}

function journeyLines(result: AgentAnalysisResult, kinds: string[]): LabelledLine[] {
  const items = result.journeys?.items ?? [];
  return items
    .filter((item) => kinds.includes(item.kind))
    .map((item) => ({ text: item.text, label: item.label, source: item.source }));
}

function journeyEmptyText(result: AgentAnalysisResult): string {
  if (!result.journeys) {
    return "This report has no users and journeys data.";
  }
  return "No users or journeys were stated in the text that was read. Business rules, if any, are listed in section 4. The trace shows what this step did.";
}

// Shows every diagram of one kind, or an honest empty message.
function diagramBlock(result: AgentAnalysisResult, kind: string, emptyText: string): ReactNode {
  const items = (result.diagrams?.items ?? []).filter((item) => item.kind === kind);
  return (
    <>
      {items.length === 0 ? (
        <EmptyNote>{emptyText}</EmptyNote>
      ) : (
        items.map((item, index) => (
          <DiagramView
            key={`${kind}-${index}`}
            code={item.mermaid}
            title={item.title}
            label={item.label}
            note={item.note}
          />
        ))
      )}
    </>
  );
}

function renderOverview(result: AgentAnalysisResult): ReactNode {
  return (
    <>
      <p>{result.analysis?.summary || "No summary was produced for this report."}</p>
      <p className="ra-muted">
        Run status: {result.status}. Provider: {result.provider.name} ({result.provider.model}).
      </p>
      <p className="ra-muted">Labels show how each item was found. Check items against the code before you rely on them.</p>
    </>
  );
}

function renderFeatures(result: AgentAnalysisResult): ReactNode {
  const features = result.analysis?.application_model?.features ?? [];
  const shots = result.screenshots;
  const shotLines: LabelledLine[] = (shots?.items ?? []).map((item) => ({
    text: item.text,
    label: item.label,
    source: item.source,
  }));
  return (
    <>
      <h3>Features from the sources</h3>
      {features.length === 0 ? (
        <EmptyNote>No features were listed for this report.</EmptyNote>
      ) : (
        <LabelledLines
          lines={features.map((feature) => ({
            text: feature.name,
            label: feature.claim_type,
            source: sourcesFor(result, feature.evidence_ids),
          }))}
        />
      )}
      <h3>From screenshots</h3>
      {shotLines.length === 0 ? (
        <EmptyNote>No screenshot text was read for this report.</EmptyNote>
      ) : (
        <LabelledLines lines={shotLines} />
      )}
      <ProblemList problems={shots?.problems ?? []} />
    </>
  );
}

function renderUsers(result: AgentAnalysisResult): ReactNode {
  const lines = journeyLines(result, ["user", "journey"]);
  return (
    <>
      {lines.length === 0 ? <EmptyNote>{journeyEmptyText(result)}</EmptyNote> : <LabelledLines lines={lines} />}
      <h3>Use case diagram</h3>
      {diagramBlock(result, "use_case", "No use case diagram was drawn for this report.")}
    </>
  );
}

function renderRules(result: AgentAnalysisResult): ReactNode {
  const lines = journeyLines(result, ["business_rule"]);
  const dropped = result.journeys?.dropped ?? 0;
  return (
    <>
      {lines.length === 0 ? <EmptyNote>{journeyEmptyText(result)}</EmptyNote> : <LabelledLines lines={lines} />}
      {dropped > 0 && (
        <p className="ra-muted">{dropped} item(s) were removed because they did not pass the checks.</p>
      )}
    </>
  );
}

function renderArchitecture(result: AgentAnalysisResult): ReactNode {
  const components = result.analysis?.application_model?.components ?? [];
  return (
    <>
      {diagramBlock(result, "architecture", "No architecture diagram was drawn for this report.")}
      <h3>Components</h3>
      {components.length === 0 ? (
        <EmptyNote>No components were listed for this report.</EmptyNote>
      ) : (
        <LabelledLines
          lines={components.map((component) => ({
            text: component.description ? `${component.name}: ${component.description}` : component.name,
            label: component.claim_type ?? "",
            source: sourcesFor(result, component.evidence_ids),
          }))}
        />
      )}
    </>
  );
}

function renderAgentFlow(result: AgentAnalysisResult): ReactNode {
  return (
    <>
      {diagramBlock(result, "agent_flow", "No agent flow diagram was drawn for this report.")}
      <h3>Steps this run took</h3>
      <ul className="ra-list">
        {result.trace.map((step, index) => (
          <li key={index}>
            <strong>{step.step}</strong>: {step.status}. {step.detail}
          </li>
        ))}
      </ul>
    </>
  );
}

function renderFolders(result: AgentAnalysisResult): ReactNode {
  if (!result.repository) {
    return <EmptyNote>No GitHub repository was analysed for this report.</EmptyNote>;
  }
  const guide = result.repository.file_guide ?? [];
  if (guide.length === 0) {
    return <EmptyNote>The repository step did not produce a file guide for this report.</EmptyNote>;
  }
  return (
    <LabelledLines
      lines={guide.map((item) => ({
        text: `${item.path}: ${item.explanation}`,
        label: item.label,
        source: item.path,
      }))}
    />
  );
}

function renderFileNotes(result: AgentAnalysisResult): ReactNode {
  const files = result.repository?.files ?? [];
  return (
    <>
      <EmptyNote>
        Function and class notes are not extracted in this version. Section 7 explains the files.
      </EmptyNote>
      {files.length > 0 && (
        <>
          <h3>Files that were read</h3>
          <ul className="ra-list">
            {files.map((file) => (
              <li key={file}>{file}</li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}

function renderDataFlow(result: AgentAnalysisResult): ReactNode {
  const flow = result.repository?.flow ?? [];
  return (
    <>
      {diagramBlock(result, "sequence", "No sequence diagram was drawn for this report.")}
      {diagramBlock(result, "state", "No state diagram was drawn for this report.")}
      <h3>Target system: how it is built (inferred)</h3>
      <p className="ra-muted">These diagrams describe the system you entered, as its own files and README describe it. The model inferred them, each step cites its source, and they are not a live trace. Check them before you rely on them.</p>
      {diagramBlock(result, "target_sequence", "The target sequence was not drawn. The system flow step may have failed or found no usable text. See section 16.")}
      {diagramBlock(result, "target_state", "The target states were not drawn. See section 16.")}
      {diagramBlock(result, "target_dataflow", "The target data flow was not drawn. See section 16.")}
      <h3>Steps from the repository</h3>
      {flow.length === 0 ? (
        <EmptyNote>No repository flow was produced for this report.</EmptyNote>
      ) : (
        <ul className="ra-list">
          {flow.map((step, index) => (
            <li key={index}>
              <strong>{step.step}</strong>
              {step.files.length > 0 ? ` (${step.files.join(", ")})` : ""}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function renderDatabase(result: AgentAnalysisResult): ReactNode {
  // Only diagrams the model drew are called a guess. Tables from CREATE TABLE statements are not.
  const modelGuess = (result.diagrams?.items ?? []).some(
    (item) => item.kind === "data_model" && !(item.note ?? "").includes("CREATE TABLE"),
  );
  return (
    <>
      <h3>Tables found in the files that were read</h3>
      {renderTableSummary(generatedOf(result)?.data_model)}
      {diagramBlock(result, "data_model", "No data model diagram was drawn for this report.")}
      {modelGuess && (
        <p className="ra-muted">
          This diagram is the model's guess from the sources. Check it against the code before you rely on it.
        </p>
      )}
    </>
  );
}

function renderApi(result: AgentAnalysisResult): ReactNode {
  return (
    <>
      <h3>Endpoints found in the files that were read</h3>
      {renderEndpointList(generatedOf(result)?.api_endpoints)}
    </>
  );
}

type DependencyItem = {
  text: string;
  label: string;
  source: string;
};

type WithDependencies = AgentAnalysisResult & {
  dependencies?: DependencyItem[];
};

// Lists the dependencies copied from requirements.txt or pyproject.toml. No AI is used for this list.
function renderTech(result: AgentAnalysisResult): ReactNode {
  const dependencies = (result as WithDependencies).dependencies ?? [];
  const hasDiagram = (result.diagrams?.items ?? []).some((item) => item.kind === "tech_stack");
  return (
    <>
      <h3>Dependencies from the dependency files</h3>
      {dependencies.length === 0 ? (
        <EmptyNote>No requirements.txt or pyproject.toml text was read for this report.</EmptyNote>
      ) : (
        <LabelledLines
          lines={dependencies.map((item) => ({
            text: item.text,
            label: item.label,
            source: item.source,
          }))}
        />
      )}
      {hasDiagram && diagramBlock(result, "tech_stack", "No technology diagram was drawn for this report.")}
    </>
  );
}

function renderSecurity(result: AgentAnalysisResult): ReactNode {
  const securityBlock = result.security as unknown as { status?: string; reason?: string } | null | undefined;
  if (securityBlock?.status === "failed") {
    return (
      <EmptyNote>
        The security reviewer did not finish in this run, so no concerns or edge cases were checked. Reason: {securityBlock.reason ?? "no reason given"}.
      </EmptyNote>
    );
  }
  const concerns = result.security?.concerns ?? [];
  const edges = result.security?.edge_cases ?? [];
  return (
    <>
      <p className="ra-muted">
        {result.security?.disclaimer ||
          "These are potential concerns from the sources. They are not verified, and this is not a penetration test."}
      </p>
      <h3>Potential concerns</h3>
      {concerns.length === 0 ? (
        <EmptyNote>No concerns were listed for this report.</EmptyNote>
      ) : (
        <ul className="ra-list">
          {concerns.map((concern, index) => (
            <li key={index}>
              <strong>{concern.title}</strong>{" "}
              <span className="ra-tag ra-tag-muted">Potential, not verified</span>
              <div className="ra-muted">Source: {concern.source}</div>
              <div>{concern.why_it_matters}</div>
              <div className="ra-muted">Suggested action: {concern.beginner_action}</div>
            </li>
          ))}
        </ul>
      )}
      <h3>Edge cases</h3>
      {edges.length === 0 ? (
        <EmptyNote>No edge cases were listed for this report.</EmptyNote>
      ) : (
        <ul className="ra-list">
          {edges.map((edge, index) => (
            <li key={index}>
              <strong>{edge.case}</strong>{" "}
              <span className="ra-tag ra-tag-muted">Potential, not verified</span>
              <div className="ra-muted">Source: {edge.source}</div>
              <div>{edge.why_it_matters}</div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function renderEstimates(): ReactNode {
  return (
    <EmptyNote>
      Estimates are not built in this version. Any estimate would be labelled as a heuristic, which means a rough rule of thumb and not a measurement.
    </EmptyNote>
  );
}

function renderBeginner(result: AgentAnalysisResult): ReactNode {
  const order = result.repository?.reading_order ?? [];
  const checklist = result.repository?.beginner_checklist ?? [];
  const glossary = result.repository?.glossary ?? [];
  return (
    <>
      <h3>Build guide for a similar system (template)</h3>
      {renderBuildGuide(generatedOf(result)?.build_guide)}
      <h3>Reading order</h3>
      {order.length === 0 ? (
        <EmptyNote>No reading order was produced for this report.</EmptyNote>
      ) : (
        <ol className="ra-list">
          {order.map((item, index) => (
            <li key={index}>{item}</li>
          ))}
        </ol>
      )}
      <h3>Checklist</h3>
      {checklist.length === 0 ? (
        <EmptyNote>No checklist was produced for this report.</EmptyNote>
      ) : (
        <ul className="ra-list">
          {checklist.map((item, index) => (
            <li key={index}>{item}</li>
          ))}
        </ul>
      )}
      <h3>Words used in this report</h3>
      {glossary.length === 0 ? (
        <EmptyNote>No glossary was produced for this report.</EmptyNote>
      ) : (
        <ul className="ra-list">
          {glossary.map((item) => (
            <li key={item.term}>
              <strong>{item.term}</strong>: {item.meaning}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function renderEvidence(result: AgentAnalysisResult): ReactNode {
  const validation = result.validation;
  const evidence = result.analysis?.application_model?.evidence ?? [];
  const websiteLines: LabelledLine[] = (result.website?.items ?? []).map((item) => ({
    text: item.claim,
    label: item.label,
    source: item.source,
  }));
  const notes = [...(result.diagrams?.problems ?? []), ...(result.screenshots?.problems ?? [])];
  return (
    <>
      <h3>Validation</h3>
      {validation ? (
        <>
          <p>
            {validation.passed
              ? "The validator passed this report."
              : "The validator found problems with this report."}{" "}
            Checks run: {validation.checks_run ?? 0}.
          </p>
          <ProblemList problems={validation.problems} />
          {validation.error ? <p className="ra-warning">{validation.error}</p> : null}
        </>
      ) : (
        <EmptyNote>No validation result is stored for this report.</EmptyNote>
      )}
      <h3>Website statements</h3>
      {websiteLines.length === 0 ? (
        <EmptyNote>No website text was read for this report.</EmptyNote>
      ) : (
        <LabelledLines lines={websiteLines} />
      )}
      <h3>Evidence the model used</h3>
      {evidence.length === 0 ? (
        <EmptyNote>No evidence list was produced for this report.</EmptyNote>
      ) : (
        <ul className="ra-list">
          {evidence.map((item) => (
            <li key={item.evidence_id}>
              {item.evidence_id}: {item.description} (source: {item.source_reference})
            </li>
          ))}
        </ul>
      )}
      <h3>Notes from diagrams and screenshots</h3>
      {notes.length === 0 ? <EmptyNote>No notes.</EmptyNote> : <ProblemList problems={notes} />}
    </>
  );
}

function renderLimits(): ReactNode {
  return (
    <ul className="ra-list">
      <li>Only public website text and public GitHub files were read. Login pages, private repositories and CAPTCHA pages are not read.</li>
      <li>Labels show the model's and the validator's view. Check them against the code.</li>
      <li>Diagrams drawn from the model are labelled inferred. Sequence, state and table diagrams are drawn from the run trace and the files that were read.</li>
      <li>Security items are potential concerns, not verified. This is not a penetration test.</li>
      <li>The endpoint list comes from route decorators in the files that were read, so it may be incomplete. Function and class notes, estimates, comparison with other apps, SQL generation and full UML or OpenAPI generation are not built.</li>
      <li>The live server may sleep when idle, so the first run can be slow.</li>
    </ul>
  );
}

const SECTIONS: SectionDef[] = [
  { title: "Overview", render: renderOverview },
  { title: "Feature list", render: renderFeatures },
  { title: "Users and journeys", render: renderUsers },
  { title: "Business rules", render: renderRules },
  { title: "Architecture diagram", render: renderArchitecture },
  { title: "Agent flow", render: renderAgentFlow },
  { title: "Folder and file guide", render: renderFolders },
  { title: "File, class and function notes", render: renderFileNotes },
  { title: "Request and data flow", render: renderDataFlow },
  { title: "Database and ER diagram", render: renderDatabase },
  { title: "API endpoints", render: renderApi },
  { title: "Technology and dependencies", render: renderTech },
  { title: "Security and edge cases", render: renderSecurity },
  { title: "Estimates", render: renderEstimates },
  { title: "Beginner guide", render: renderBeginner },
  { title: "Evidence and validation", render: renderEvidence },
  { title: "Limits", render: renderLimits },
];

export function ReportPage({ result, onBack }: ReportPageProps) {
  const [activeIndex, setActiveIndex] = useState(0);
  const [downloading, setDownloading] = useState<ReportFormat | null>(null);
  const [messageText, setMessageText] = useState("");

  async function handleDownload(format: ReportFormat) {
    setDownloading(format);
    setMessageText("");
    try {
      await downloadAgentReport(format, result);
    } catch (error) {
      setMessageText(error instanceof Error ? error.message : "The download failed.");
    } finally {
      setDownloading(null);
    }
  }

  return (
    <main className="ra-page">
      <div className="ra-wrap">
        <header className="ra-top ra-noprint">
          <button type="button" className="ra-ghost" onClick={onBack}>
            Back to dashboard
          </button>
          <div className="ra-actions">
            <button type="button" className="ra-ghost" onClick={() => window.print()}>
              Print or save as PDF
            </button>
            {FORMATS.map((item) => (
              <button
                key={item.format}
                type="button"
                className="ra-ghost"
                disabled={downloading !== null}
                onClick={() => handleDownload(item.format)}
              >
                {downloading === item.format ? "Preparing..." : item.label}
              </button>
            ))}
          </div>
        </header>
        <h1 className="ra-report-title">Report for {result.app_name}</h1>
        <p className="ra-muted ra-noprint">
          In the print window, choose Save as PDF as the destination.
        </p>
        {messageText && <p className="ra-warning ra-noprint">{messageText}</p>}
        <nav className="ra-tabs ra-noprint" aria-label="Report sections">
          {SECTIONS.map((section, index) => (
            <button
              key={section.title}
              type="button"
              className={index === activeIndex ? "ra-tab ra-tab-active" : "ra-tab"}
              onClick={() => setActiveIndex(index)}
            >
              {index + 1}. {section.title}
            </button>
          ))}
        </nav>
        {SECTIONS.map((section, index) => (
          <section key={section.title} className="ra-panel" hidden={index !== activeIndex}>
            <Card title={`${index + 1}. ${section.title}`}>{section.render(result)}</Card>
          </section>
        ))}
      </div>
    </main>
  );
}