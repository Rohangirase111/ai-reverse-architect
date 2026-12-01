
import type { ChangeEvent, ReactNode } from "react";
import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  ArrowLeft,
  Bell,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clock3,
  Code2,
  Database,
  FileCode2,
  FileImage,
  FileText,
  FolderKanban,
  Gauge,
  LayoutDashboard,
  Loader2,
  Menu,
  Network,
  Plus,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Upload,
  Workflow,
  X,
  Zap,
} from "lucide-react";
import {
  checkBackendHealth,
  uploadEvidence,
  analyzeApplication,
  type EvidenceRecord,
} from "./api";
import "./App.css";
import { AgentPage } from "./AgentPage";

type Page =
  | "overview"
  | "new-analysis"
  | "history"
  | "architecture"
  | "settings"
  | "agents";


type AnalysisResult = {
  appName: string;
  summary: string;
  features: {
    name: string;
    description: string;
    status: string;
    evidenceIds: string[];
    confidence: number | null;
  }[];
  coverage: number;
  claims: number;
  supportedClaims: number;
  unsupportedClaims: number;
  contradictions: {
    id: string;
    description: string;
    severity: string;
    claimIds: string[];
  }[];
  questions: {
    id: string;
    question: string;
    reason: string | null;
  }[];
  claimDetails: {
    id: string;
    subject: string;
    predicate: string;
    value: string;
    type: string;
    evidenceIds: string[];
    confidence: number | null;
    rationale: string | null;
  }[];
  screens: {
    id: string;
    name: string;
    purpose: string;
  }[];
  components: {
    id: string;
    name: string;
    description: string;
    type: string;
  }[];
  workflows: {
    id: string;
    name: string;
    description: string;
    steps: string[];
  }[];
  technologies: string[];
  dataEntities: {
    id: string;
    name: string;
    description: string;
    attributes: string[];
  }[];
  uncertainties: string[];
  sample: boolean;
};



const sampleResult: AnalysisResult = {
  appName: "Travel Planner",
  summary:
    "A travel application that helps users discover destinations, explore travel information and organize personalized itineraries.",
  features: [
    {
      name: "Destination discovery",
      description: "Users can explore available travel destinations.",
      status: "observed",
      evidenceIds: [],
      confidence: null,
    },
    {
      name: "Personalized recommendations",
      description: "The application may recommend destinations based on user preferences.",
      status: "inferred",
      evidenceIds: [],
      confidence: null,
    },
    {
      name: "Multi-day itinerary",
      description: "Users can organize travel activities into an itinerary.",
      status: "observed",
      evidenceIds: [],
      confidence: null,
    },
    {
      name: "Budget planning",
      description: "A possible feature for managing travel expenses.",
      status: "inferred",
      evidenceIds: [],
      confidence: null,
    },
  ],
  coverage: 75,
  claims: 8,
  supportedClaims: 6,
  unsupportedClaims: 2,
  contradictions: [
    {
      id: "demo-1",
      description: "Illustrative contradiction for demonstration only.",
      severity: "medium",
      claimIds: [],
    },
  ],
  questions: [
    {
      id: "demo-q1",
      question: "Which external map provider is used?",
      reason: "Not established by the demonstration data.",
    },
  ],
  claimDetails: [],
  screens: [],
  components: [],
  workflows: [],
  technologies: [],
  dataEntities: [],
  uncertainties: ["Demonstration data only."],
  sample: true,
};


function App() {
  const [page, setPage] = useState<Page>("overview");
  const [backendStatus, setBackendStatus] = useState<
    "checking" | "online" | "offline"
  >("checking");
  const [mobileMenu, setMobileMenu] = useState(false);

  const [appName, setAppName] = useState("");
  const [description, setDescription] = useState("");
  const [screenshots, setScreenshots] = useState<File[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState("");
  const [uploadMessage, setUploadMessage] = useState("");
  const [evidence, setEvidence] = useState<EvidenceRecord[]>([]);
  const [result, setResult] = useState<AnalysisResult | null>(null);

  useEffect(() => {
    checkBackendHealth()
      .then((healthy) => setBackendStatus(healthy ? "online" : "offline"))
      .catch(() => setBackendStatus("offline"));
  }, []);

  function navigate(nextPage: Page) {
    setPage(nextPage);
    setMobileMenu(false);
    setError("");
  }

  function goBack() {
    setError("");
    setPage("overview");
    setMobileMenu(false);
  }

  function handleScreenshotChange(
    event: ChangeEvent<HTMLInputElement> ,
  ) {
    const files = Array.from(event.target.files ?? []);
    const combined = [...screenshots, ...files];

    if (combined.length > 10) {
      setError("You can upload a maximum of 10 screenshots.");
      return;
    }

    const invalid = combined.find(
      (file) =>
        !["image/png", "image/jpeg", "image/webp"].includes(file.type) ||
        file.size > 5 * 1024 * 1024,
    );

    if (invalid) {
      setError("Use PNG, JPG or WebP images, maximum 5 MB each.");
      return;
    }

    setScreenshots(combined);
    setEvidence([]);
    setUploadMessage("");
    setError("");
    event.target.value = "";
  }

  function removeScreenshot(index: number) {
    setScreenshots((current) =>
      current.filter((_, fileIndex) => fileIndex !== index),
    );
    setEvidence([]);
    setUploadMessage("");
  }

  async function handleEvidenceUpload() {
    setError("");
    setUploadMessage("");

    if (!appName.trim()) {
      setError("Please enter an application name.");
      return;
    }

    if (description.trim().length < 20) {
      setError("Description must contain at least 20 characters.");
      return;
    }

    setIsUploading(true);

    try {
      const response = await uploadEvidence(
        appName.trim(),
        description.trim(),
        screenshots,
      );

      setEvidence(response.evidence);
      setUploadMessage(
        `Successfully registered ${response.evidence_count} evidence records.`,
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Evidence upload failed.",
      );
    } finally {
      setIsUploading(false);
    }
  }

  async function handleRunAnalysis() {
    setError("");
    setUploadMessage("");

    if (!appName.trim()) {
      setError("Please enter an application name.");
      return;
    }

    if (description.trim().length < 20) {
      setError("Description must contain at least 20 characters.");
      return;
    }

    if (backendStatus !== "online") {
      setError("FastAPI backend is offline. Please restart the backend.");
      return;
    }

    setIsAnalyzing(true);

    try {
      let registeredEvidence = evidence;

      if (registeredEvidence.length === 0) {
        const uploadResponse = await uploadEvidence(
          appName.trim(),
          description.trim(),
          screenshots,
        );

        registeredEvidence = uploadResponse.evidence;
        setEvidence(registeredEvidence);
        setUploadMessage(
          `Successfully registered ${uploadResponse.evidence_count} evidence records.`,
        );
      }

      const response = await analyzeApplication(
        appName.trim(),
        description.trim(),
        registeredEvidence,
      );

      const model = response.application_model;
      const reconciliation = model?.reconciliation;

      const structuredFeatures = (model?.features ?? []).map(
        (feature, index) => ({
          name: feature.name || `Feature ${index + 1}`,
          description: feature.description || "No description provided.",
          status: feature.claim_type || "unknown",
          evidenceIds: feature.evidence_ids ?? [],
          confidence: feature.confidence ?? null,
        }),
      );

      const fallbackFeatures = (response.features ?? []).map(
        (feature, index) => ({
          name: feature || `Feature ${index + 1}`,
          description: "No structured description was returned.",
          status: "unknown",
          evidenceIds: [],
          confidence: null,
        }),
      );

      const claimDetails = (reconciliation?.claims ?? []).map((claim) => ({
        id: claim.claim_id,
        subject: claim.subject,
        predicate: claim.predicate,
        value: claim.value,
        type: claim.claim_type,
        evidenceIds: claim.evidence_ids ?? [],
        confidence: claim.confidence ?? null,
        rationale: claim.confidence_rationale ?? null,
      }));

      setResult({
        appName: response.app_name,
        summary: response.summary,
        features:
          structuredFeatures.length > 0
            ? structuredFeatures
            : fallbackFeatures,
        coverage: reconciliation?.evidence_coverage ?? 0,
        claims: reconciliation?.total_claims ?? claimDetails.length,
        supportedClaims: reconciliation?.supported_claims ?? 0,
        unsupportedClaims: reconciliation?.unsupported_claims ?? 0,
        contradictions: (reconciliation?.contradictions ?? []).map(
          (item) => ({
            id: item.contradiction_id,
            description: item.description,
            severity: item.severity,
            claimIds: item.claim_ids,
          }),
        ),
        questions: (reconciliation?.unresolved_questions ?? []).map(
          (item) => ({
            id: item.question_id,
            question: item.question,
            reason: item.reason,
          }),
        ),
        claimDetails,
        screens: (model?.screens ?? []).map((screen) => ({
          id: screen.screen_id,
          name: screen.name,
          purpose: screen.purpose ?? "Purpose not established.",
        })),
        components: (model?.components ?? []).map((component) => ({
          id: component.component_id,
          name: component.name,
          description: component.description ?? "No description provided.",
          type: component.component_type ?? "Unclassified",
        })),
        workflows: (model?.workflows ?? []).map((workflow) => ({
          id: workflow.workflow_id,
          name: workflow.name,
          description: workflow.description ?? "No description provided.",
          steps: workflow.steps
            .slice()
            .sort((a, b) => a.order - b.order)
            .map((step) => step.action),
        })),
        technologies: model?.technologies ?? [],
        dataEntities: (model?.data_entities ?? []).map((entity) => ({
          id: entity.entity_id,
          name: entity.name,
          description: entity.description ?? "No description provided.",
          attributes: entity.attributes ?? [],
        })),
        uncertainties: model?.uncertainties ?? [],
        sample: false,
      });

      setPage("architecture");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Analysis could not be completed.",
      );
    } finally {
      setIsAnalyzing(false);
    }
  }

  function runDemoAnalysis() {
    // Loads the labelled sample result. It never calls Gemini or the backend.
    setError("");
    setUploadMessage("");
    setResult(sampleResult);
    setPage("architecture");
  }

  function startNewAnalysis() {
    setAppName("");
    setDescription("");
    setScreenshots([]);
    setEvidence([]);
    setUploadMessage("");
    setError("");
    setResult(null);
    setPage("new-analysis");
  }

  const navigation = [
    { id: "overview" as Page, label: "Overview", icon: LayoutDashboard },
    { id: "new-analysis" as Page, label: "New analysis", icon: Plus },
    { id: "history" as Page, label: "Analysis history", icon: Clock3 },
    { id: "architecture" as Page, label: "Results & architecture", icon: Network },
    { id: "agents" as Page, label: "Multi-agent analysis", icon: Workflow },
    { id: "settings" as Page, label: "Settings", icon: Settings },
  ];

  return (
    <div className="app-shell">
      {mobileMenu && (
        <button
          className="mobile-backdrop"
          onClick={() => setMobileMenu(false)}
          aria-label="Close navigation"
        />
      )}

      <aside className={`sidebar ${mobileMenu ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">
            <Network size={22} />
          </div>
          <div>
            <div className="brand-name">Reverse Architect</div>
            <div className="brand-caption">AI ENGINEERING WORKSPACE</div>
          </div>
          <button
            className="icon-button sidebar-close"
            onClick={() => setMobileMenu(false)}
            aria-label="Close menu"
          >
            <X size={18} />
          </button>
        </div>

        <div className="workspace-label">WORKSPACE</div>
        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                className={`nav-item ${page === item.id ? "active" : ""}`}
                onClick={() => navigate(item.id)}
              >
                <Icon size={18} />
                <span>{item.label}</span>
                {item.id === "new-analysis" && (
                  <span className="nav-plus">+</span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="help-card">
            <div className="help-icon"><CircleHelp size={18} /></div>
            <div>
              <strong>Need assistance?</strong>
              <p>Explore the project workflow.</p>
            </div>
          </div>
          <div className="profile">
            <div className="avatar">RA</div>
            <div className="profile-text">
              <strong>Developer workspace</strong>
              <span>Local environment</span>
            </div>
            <ChevronDown size={16} />
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            {page !== "overview" && (
              <button
                className="icon-button"
                onClick={goBack}
                aria-label="Back to dashboard"
                title="Back to dashboard"
              >
                <ArrowLeft size={18} />
              </button>
            )}
            <button
              className="icon-button menu-toggle"
              onClick={() => setMobileMenu(true)}
              aria-label="Open navigation"
            >
              <Menu size={20} />
            </button>
            <div className="breadcrumb">
              Workspace <span>/</span>{" "}
              <strong>
                {navigation.find((item) => item.id === page)?.label}
              </strong>
            </div>
          </div>
          <div className="topbar-right">
            <div className={`connection ${backendStatus}`}>
              <span className="connection-dot" />
              API {backendStatus === "checking" ? "Checking" : backendStatus}
            </div>
            <button className="icon-button notification-button" aria-label="Notifications">
              <Bell size={18} />
            </button>
            <div className="top-avatar">RA</div>
          </div>
        </header>

        <div className="content">
          {page === "overview" && (
            <Overview
              onNewAnalysis={startNewAnalysis}
              onHistory={() => navigate("history")}
              backendStatus={backendStatus}
              result={result}
            />
          )}

          {page === "new-analysis" && (
            <NewAnalysis
              appName={appName}
              setAppName={setAppName}
              description={description}
              setDescription={setDescription}
              screenshots={screenshots}
              onScreenshotChange={handleScreenshotChange}
              onRemoveScreenshot={removeScreenshot}
              onUpload={handleEvidenceUpload}
              onAnalyze={handleRunAnalysis}
              onDemo={runDemoAnalysis}
              isUploading={isUploading}
              isAnalyzing={isAnalyzing}
              error={error}
              uploadMessage={uploadMessage}
              setEvidence={setEvidence}
              setUploadMessage={setUploadMessage}
              evidenceCount={evidence.length}
            />
          )}

          {page === "history" && (
            <History
              result={result}
              onNewAnalysis={startNewAnalysis}
              onOpenResults={() => navigate("architecture")}
            />
          )}

          {page === "architecture" && (
            <Results
              result={result}
              onNewAnalysis={startNewAnalysis}
            />
          )}

          {page === "agents" && <AgentPage />}
          {page === "settings" && (
            <SettingsPage backendStatus={backendStatus} />
          )}
        </div>
      </main>
    </div>
  );
}

function PageHeading({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action}
    </div>
  );
}

function Overview({
  onNewAnalysis,
  onHistory,
  backendStatus,
  result,
}: {
  onNewAnalysis: () => void;
  onHistory: () => void;
  backendStatus: string;
  result: AnalysisResult | null;
}) {
  return (
    <>
      <PageHeading
        eyebrow="YOUR ENGINEERING WORKSPACE"
        title="Good to see you."
        description="Reverse engineer applications. Reconstruct their technical blueprints."
        action={
          <button className="primary-button" onClick={onNewAnalysis}>
            <Plus size={17} /> New analysis
          </button>
        }
      />

      <section className="hero-panel">
        <div className="hero-content">
          <div className="hero-tag"><Sparkles size={14} /> EVIDENCE-DRIVEN AI</div>
          <h2>Understand any application.<br />Reconstruct its architecture.</h2>
          <p>
            Start with screenshots and a description. Build a structured,
            evidence-backed technical blueprint.
          </p>
          <button className="hero-button" onClick={onNewAnalysis}>
            Start your first analysis <ArrowRight size={17} />
          </button>
        </div>
        <div className="hero-graphic">
          <div className="graphic-orbit orbit-one" />
          <div className="graphic-orbit orbit-two" />
          <div className="graphic-core"><Network size={38} /></div>
          <div className="graphic-node node-one"><Code2 size={19} /></div>
          <div className="graphic-node node-two"><Database size={19} /></div>
          <div className="graphic-node node-three"><Workflow size={19} /></div>
          <div className="graphic-node node-four"><FileText size={19} /></div>
        </div>
      </section>

      <div className="section-title-row">
        <div>
          <h2>Workspace overview</h2>
          <p>Your analysis activity at a glance.</p>
        </div>
        <span className="muted-label">LOCAL WORKSPACE</span>
      </div>

      <div className="stats-grid">
        <StatCard icon={FolderKanban} label="Total analyses" value={result && !result.sample ? "1" : "0"} change="Projects analyzed" />
        <StatCard icon={CheckCircle2} label="Completed" value={result && !result.sample ? "1" : "0"} change="Successfully completed" />
        <StatCard icon={Gauge} label="Evidence coverage" value={result && !result.sample ? `${result.coverage}%` : "—"} change="Reference coverage" />
        <StatCard icon={AlertTriangle} label="Contradictions" value={result && !result.sample ? String(result.contradictions.length) : "—"} change="Requires review" />
      </div>

      <div className="lower-grid">
        <section className="panel recent-panel">
          <div className="panel-heading">
            <div>
              <h3>Recent analyses</h3>
              <p>Your latest application reconstructions.</p>
            </div>
            <button className="text-button" onClick={onHistory}>View all <ArrowRight size={15} /></button>
          </div>
          {result ? (
            <div className="recent-item">
              <div className="recent-icon"><FileCode2 size={19} /></div>
              <div className="recent-info">
                <strong>{result.appName}</strong>
                <span>{result.sample ? "Demo analysis · Sample data" : "Analysis"}</span>
              </div>
              <span className="status-pill">Available</span>
            </div>
          ) : (
            <div className="empty-state">
              <div className="empty-icon"><FolderKanban size={23} /></div>
              <strong>No analyses yet</strong>
              <span>Your projects will appear here.</span>
              <button className="text-button" onClick={onNewAnalysis}>Create an analysis <ArrowRight size={15} /></button>
            </div>
          )}
        </section>

        <section className="panel system-panel">
          <div className="panel-heading">
            <div>
              <h3>System status</h3>
              <p>Local development services.</p>
            </div>
            <Activity size={18} className="subtle-icon" />
          </div>
          <SystemRow icon={Code2} label="Frontend" value="Running" good />
          <SystemRow icon={Activity} label="FastAPI backend" value={backendStatus === "online" ? "Connected" : backendStatus === "checking" ? "Checking" : "Offline"} good={backendStatus === "online"} />
          <SystemRow icon={Zap} label="Gemini provider" value="Availability pending" />
        </section>
      </div>
    </>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  change,
}: {
  icon: typeof Activity;
  label: string;
  value: string;
  change: string;
}) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <div className="stat-icon"><Icon size={18} /></div>
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-change">{change}</div>
    </div>
  );
}

function SystemRow({
  icon: Icon,
  label,
  value,
  good,
}: {
  icon: typeof Activity;
  label: string;
  value: string;
  good?: boolean;
}) {
  return (
    <div className="system-row">
      <div className="system-row-icon"><Icon size={16} /></div>
      <span>{label}</span>
      <strong className={good ? "good-text" : ""}>{value}</strong>
    </div>
  );
}

function NewAnalysis({
  appName,
  setAppName,
  description,
  setDescription,
  screenshots,
  onScreenshotChange,
  onRemoveScreenshot,
  onUpload,
  onAnalyze,
  onDemo,
  isUploading,
  isAnalyzing,
  error,
  uploadMessage,
  setEvidence,
  setUploadMessage,
  evidenceCount,
}: {
  appName: string;
  setAppName: (value: string) => void;
  description: string;
  setDescription: (value: string) => void;
  screenshots: File[];
  onScreenshotChange: (event: ChangeEvent<HTMLInputElement>) => void;
  onRemoveScreenshot: (index: number) => void;
  onUpload: () => void;
  onAnalyze: () => void;
  onDemo: () => void;
  isUploading: boolean;
  isAnalyzing: boolean;
  error: string;
  uploadMessage: string;
  setEvidence: (value: EvidenceRecord[]) => void;
  setUploadMessage: (value: string) => void;
  evidenceCount: number;
}) {
  return (
    <>
      <PageHeading
        eyebrow="APPLICATION RECONSTRUCTION"
        title="New analysis"
        description="Provide application details and visual evidence to begin."
      />

      <div className="analysis-layout">
        <section className="panel form-panel">
          <div className="form-section-heading">
            <div className="step-number">01</div>
            <div>
              <h3>Application details</h3>
              <p>Tell us what application you want to reconstruct.</p>
            </div>
          </div>

          <label className="field-label" htmlFor="app-name">Application name <span>*</span></label>
          <input
            id="app-name"
            className="text-input"
            placeholder="e.g. Travel Planner"
            value={appName}
            maxLength={100}
            onChange={(event) => {
              setAppName(event.target.value);
              setEvidence([]);
              setUploadMessage("");
            }}
          />

          <div className="label-with-count">
            <label className="field-label" htmlFor="app-description">Application description <span>*</span></label>
            <span>{description.length}/5000</span>
          </div>
          <textarea
            id="app-description"
            className="text-input description-input"
            placeholder="Describe the purpose, functionality, users and behavior of the application..."
            value={description}
            maxLength={5000}
            onChange={(event) => {
              setDescription(event.target.value);
              setEvidence([]);
              setUploadMessage("");
            }}
          />
          <div className="field-hint">Minimum 20 characters. More detail can improve analysis quality.</div>

          <div className="form-divider" />

          <div className="form-section-heading">
            <div className="step-number">02</div>
            <div>
              <h3>Visual evidence</h3>
              <p>Upload up to 10 application screenshots.</p>
            </div>
          </div>

          <label className="upload-zone">
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp"
              multiple
              onChange={onScreenshotChange}
            />
            <div className="upload-icon"><Upload size={22} /></div>
            <strong>Click to upload screenshots</strong>
            <span>PNG, JPG or WebP · Maximum 5 MB per image</span>
          </label>

          {screenshots.length > 0 && (
            <div className="preview-grid">
              {screenshots.map((file, index) => (
                <div className="preview-card" key={`${file.name}-${index}`}>
                  <img src={URL.createObjectURL(file)} alt={file.name} />
                  <button
                    className="remove-preview"
                    onClick={() => onRemoveScreenshot(index)}
                    aria-label={`Remove ${file.name}`}
                  >
                    <X size={14} />
                  </button>
                  <span>{file.name}</span>
                </div>
              ))}
            </div>
          )}

          {error && <div className="message error-message"><AlertTriangle size={16} /> {error}</div>}
          {uploadMessage && <div className="message success-message"><CheckCircle2 size={16} /> {uploadMessage}</div>}

          {evidenceCount > 0 && (
            <div className="evidence-confirmation">
              <CheckCircle2 size={16} /> {evidenceCount} evidence records registered by the backend.
            </div>
          )}

          <div className="form-actions">
            <button
              className="secondary-button"
              onClick={onUpload}
              disabled={isUploading || isAnalyzing}
            >
              {isUploading ? (
                <Loader2 className="spin" size={17} />
              ) : (
                <Upload size={17} />
              )}
              {isUploading ? "Uploading..." : "Register evidence"}
            </button>

            <button
              className="primary-button"
              onClick={onAnalyze}
              disabled={isUploading || isAnalyzing}
            >
              {isAnalyzing ? (
                <Loader2 className="spin" size={17} />
              ) : (
                <Sparkles size={17} />
              )}
              {isAnalyzing ? "Analyzing application..." : "Run complete analysis"}
            </button>

            <button
              className="text-button"
              onClick={onDemo}
              disabled={isUploading || isAnalyzing}
            >
              Preview demo results
            </button>
          </div>
          <p className="demo-note">
            Demo results are illustrative sample data, not generated by Gemini.
            Registering evidence uses your local FastAPI backend.
          </p>
        </section>

        <aside className="analysis-aside">
          <div className="panel guidance-panel">
            <div className="guidance-icon"><ShieldCheck size={21} /></div>
            <h3>Evidence-first analysis</h3>
            <p>AI Reverse Architect distinguishes what is observed, inferred, recommended and unknown.</p>
            <div className="classification-list">
              <span><i className="class-dot observed" /> Observed</span>
              <span><i className="class-dot inferred" /> Inferred</span>
              <span><i className="class-dot recommended" /> Recommended</span>
              <span><i className="class-dot unknown" /> Unknown</span>
            </div>
          </div>
          <div className="panel guidance-panel">
            <div className="guidance-icon purple"><FileImage size={21} /></div>
            <h3>Good screenshots help</h3>
            <p>Include different screens, navigation states, forms, dialogs and important application flows.</p>
          </div>
          <div className="privacy-note">
            <ShieldCheck size={17} />
            <span>Only upload screenshots you are authorized to analyze. Avoid including passwords or personal information.</span>
          </div>
        </aside>
      </div>
    </>
  );
}

function History({
  result,
  onNewAnalysis,
  onOpenResults,
}: {
  result: AnalysisResult | null;
  onNewAnalysis: () => void;
  onOpenResults: () => void;
}) {
  return (
    <>
      <PageHeading
        eyebrow="PROJECT LIBRARY"
        title="Analysis history"
        description="Review application analyses created in this session."
        action={<button className="primary-button" onClick={onNewAnalysis}><Plus size={17} /> New analysis</button>}
      />
      <section className="panel history-panel">
        {result ? (
          <button className="history-row" onClick={onOpenResults}>
            <div className="recent-icon"><FileCode2 size={20} /></div>
            <div className="recent-info">
              <strong>{result.appName}</strong>
             <span>
               {result.sample ? "Demo data · Current browser session" : "Analysis · Current browser session"}
             </span>
            </div>
            <span className="status-pill">{result.sample ? "Sample" : "Completed"}</span>
            <ArrowRight size={17} />
          </button>
        ) : (
          <div className="empty-state large-empty">
            <div className="empty-icon"><Search size={24} /></div>
            <strong>No analysis history</strong>
            <span>Start an analysis to see it listed here.</span>
            <button className="primary-button" onClick={onNewAnalysis}><Plus size={16} /> Create analysis</button>
          </div>
        )}
      </section>
    </>
  );
}


function Results({
  result,
  onNewAnalysis,
}: {
  result: AnalysisResult | null;
  onNewAnalysis: () => void;
}) {
  if (!result) {
    return (
      <>
        <PageHeading
          eyebrow="TECHNICAL BLUEPRINT"
          title="Results & architecture"
          description="Your reconstructed application model will appear here."
        />
        <section className="panel empty-results">
          <div className="empty-icon"><Network size={26} /></div>
          <h3>No analysis selected</h3>
          <p>Create a new analysis to explore this workspace.</p>
          <button className="primary-button" onClick={onNewAnalysis}>
            <Plus size={17} /> Start analysis
          </button>
        </section>
      </>
    );
  }

  return (
    <>
      <PageHeading
        eyebrow="TECHNICAL BLUEPRINT"
        title={result.appName}
        description={result.summary}
        action={
          <button className="secondary-button" onClick={onNewAnalysis}>
            <Plus size={16} /> New analysis
          </button>
        }
      />

      {result.sample && (
        <div className="demo-banner">
          <Sparkles size={17} />
          <div>
            <strong>Demonstration data</strong>
            <span>
              This is illustrative sample output. It has not been generated or verified by Gemini.
            </span>
          </div>
        </div>
      )}

      <div className="stats-grid result-stats">
        <StatCard
          icon={FileText}
          label="Claims"
          value={result.sample ? String(result.claims) : String(result.claims)}
          change={result.sample ? "Demo claims" : "Backend reconciliation report"}
        />
        <StatCard
          icon={ShieldCheck}
          label="Evidence coverage"
          value={`${result.coverage.toFixed(1)}%`}
          change="Claims with evidence references"
        />
        <StatCard
          icon={AlertTriangle}
          label="Contradictions"
          value={String(result.contradictions.length)}
          change="Detected conflicting claims"
        />
        <StatCard
          icon={CircleHelp}
          label="Open questions"
          value={String(result.questions.length)}
          change="Unresolved questions"
        />
      </div>

      <section className="panel feature-panel">
        <div className="panel-heading">
          <div>
            <h3>Feature inventory</h3>
            <p>Features returned by the application analysis.</p>
          </div>
          <span className="muted-label">{result.features.length} FEATURES</span>
        </div>

        {result.features.length === 0 ? (
          <p className="empty-state">No structured features were returned.</p>
        ) : (
          <div className="feature-list">
            {result.features.map((feature, index) => (
              <div className="feature-row" key={`${feature.name}-${index}`}>
                <div className="feature-index">
                  {String(index + 1).padStart(2, "0")}
                </div>
                <div className="feature-info">
                  <strong>{feature.name}</strong>
                  <span>{feature.description}</span>
                  <small>
                    Evidence: {feature.evidenceIds.length}
                    {feature.confidence !== null
                      ? ` · Confidence: ${(feature.confidence * 100).toFixed(0)}%`
                      : ""}
                  </small>
                </div>
                <span className={`classification ${feature.status.toLowerCase()}`}>
                  {feature.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="panel feature-panel">
        <div className="panel-heading">
          <div>
            <h3>Evidence reconciliation</h3>
            <p>Claims, their sources and confidence rationale.</p>
          </div>
          <span className="muted-label">{result.claimDetails.length} CLAIMS</span>
        </div>

        {result.claimDetails.length === 0 ? (
          <p className="empty-state">
            No claims were returned in the reconciliation report.
          </p>
        ) : (
          <div className="feature-list">
            {result.claimDetails.map((claim) => (
              <div className="feature-row" key={claim.id}>
                <div className="feature-info">
                  <strong>{claim.subject}: {claim.value}</strong>
                  <span>{claim.predicate}</span>
                  <small>
                    Type: {claim.type} · Evidence references: {claim.evidenceIds.length}
                    {claim.confidence !== null
                      ? ` · Confidence: ${(claim.confidence * 100).toFixed(0)}%`
                      : ""}
                  </small>
                  {claim.rationale && <small>{claim.rationale}</small>}
                  {claim.evidenceIds.length > 0 && (
                    <small>Evidence IDs: {claim.evidenceIds.join(", ")}</small>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        <div className="check-row">
          <CheckCircle2 size={16} />
          Supported claims: {result.supportedClaims}
        </div>
        <div className="check-row">
          <AlertTriangle size={16} />
          Unsupported claims: {result.unsupportedClaims}
        </div>
      </section>

      <section className="panel feature-panel">
        <div className="panel-heading">
          <div>
            <h3>Contradictions</h3>
            <p>Conflicting claims identified by reconciliation.</p>
          </div>
          <span className="muted-label">{result.contradictions.length} FOUND</span>
        </div>

        {result.contradictions.length === 0 ? (
          <p className="empty-state">No contradictions were returned.</p>
        ) : (
          <div className="feature-list">
            {result.contradictions.map((item) => (
              <div className="feature-row" key={item.id}>
                <div className="feature-info">
                  <strong>{item.description}</strong>
                  <span>Severity: {item.severity}</span>
                  <small>Related claims: {item.claimIds.join(", ") || "Not specified"}</small>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="panel feature-panel">
        <div className="panel-heading">
          <div>
            <h3>Unresolved questions</h3>
            <p>Information requiring further investigation.</p>
          </div>
          <span className="muted-label">{result.questions.length} OPEN</span>
        </div>

        {result.questions.length === 0 ? (
          <p className="empty-state">No unresolved questions were returned.</p>
        ) : (
          <div className="feature-list">
            {result.questions.map((item) => (
              <div className="feature-row" key={item.id}>
                <div className="feature-info">
                  <strong>{item.question}</strong>
                  <span>{item.reason ?? "No reason supplied."}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="lower-grid result-lower">
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>Application screens</h3>
              <p>Screen inventory from the structured model.</p>
            </div>
            <FileImage size={18} className="subtle-icon" />
          </div>
          {result.screens.length === 0 ? (
            <p className="empty-state">No screens identified.</p>
          ) : result.screens.map((screen) => (
            <div className="check-row" key={screen.id}>
              <FileImage size={16} />
              <span><strong>{screen.name}</strong> — {screen.purpose}</span>
            </div>
          ))}
        </section>

        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>Application components</h3>
              <p>Components identified from available evidence.</p>
            </div>
            <Network size={18} className="subtle-icon" />
          </div>
          {result.components.length === 0 ? (
            <p className="empty-state">No components identified.</p>
          ) : result.components.map((component) => (
            <div className="check-row" key={component.id}>
              <Code2 size={16} />
              <span>
                <strong>{component.name}</strong> — {component.type}: {component.description}
              </span>
            </div>
          ))}
        </section>
      </div>

      <section className="panel feature-panel">
        <div className="panel-heading">
          <div>
            <h3>User workflows</h3>
            <p>Ordered steps returned by the application model.</p>
          </div>
          <Workflow size={18} className="subtle-icon" />
        </div>
        {result.workflows.length === 0 ? (
          <p className="empty-state">No workflows identified.</p>
        ) : result.workflows.map((workflow) => (
          <div className="feature-row" key={workflow.id}>
            <div className="feature-info">
              <strong>{workflow.name}</strong>
              <span>{workflow.description}</span>
              {workflow.steps.map((step, index) => (
                <small key={`${workflow.id}-${index}`}>
                  {index + 1}. {step}
                </small>
              ))}
            </div>
          </div>
        ))}
      </section>

      <section className="panel feature-panel">
        <div className="panel-heading">
          <div>
            <h3>Data model</h3>
            <p>Entities and attributes inferred or observed from the available evidence.</p>
          </div>
          <Database size={18} className="subtle-icon" />
        </div>
        {result.dataEntities.length === 0 ? (
          <p className="empty-state">No data entities identified. Database structure remains unknown.</p>
        ) : result.dataEntities.map((entity) => (
          <div className="feature-row" key={entity.id}>
            <div className="feature-info">
              <strong>{entity.name}</strong>
              <span>{entity.description}</span>
              <small>Attributes: {entity.attributes.join(", ") || "Not specified"}</small>
            </div>
          </div>
        ))}
      </section>

      <section className="panel feature-panel">
        <div className="panel-heading">
          <div>
            <h3>Technologies and uncertainties</h3>
            <p>Technology claims and areas where evidence is incomplete.</p>
          </div>
          <ShieldCheck size={18} className="subtle-icon" />
        </div>
        <strong>Technologies</strong>
        <p>{result.technologies.join(", ") || "No technologies identified."}</p>
        <strong>Uncertainties</strong>
        {result.uncertainties.length === 0 ? (
          <p>No uncertainties were returned.</p>
        ) : (
          result.uncertainties.map((item, index) => (
            <div className="check-row" key={index}>
              <CircleHelp size={16} /> {item}
            </div>
          ))
        )}
      </section>
    </>
  );
}


function SettingsPage({ backendStatus }: { backendStatus: string }) {
  return (
    <>
      <PageHeading eyebrow="CONFIGURATION" title="Settings" description="Local environment and service configuration." />
      <section className="panel settings-panel">
        <h3>Service connections</h3>
        <SystemRow icon={Code2} label="Frontend" value="Vite development server" good />
        <SystemRow icon={Activity} label="FastAPI" value={backendStatus} good={backendStatus === "online"} />
        <SystemRow icon={Zap} label="Gemini" value="Configured; live generation pending" />
        <div className="settings-divider" />
        <h3>Project principles</h3>
        <p>Evidence-driven claims · Validated structured output · Provider independence · Secure input handling.</p>
      </section>
    </>
  );
}

export default App;
