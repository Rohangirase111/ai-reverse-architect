import { getStoredToken } from "./api";

const AGENT_API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

// Limits shared with the backend. The backend checks them too.
export const MAX_SCREENSHOTS = 10;
export const MAX_SCREENSHOT_BYTES = 5 * 1024 * 1024;
export const ALLOWED_SCREENSHOT_TYPES: string[] = ["image/png", "image/jpeg", "image/webp"];

export interface AgentTraceItem {
  step: string;
  status: string;
  detail: string;
}

export interface WebsiteItem {
  claim: string;
  label: string;
  source: string;
}

export interface WebsiteResult {
  status: string;
  reason?: string;
  source_url: string | null;
  overview?: string;
  items?: WebsiteItem[];
}

export interface RepoFileGuideItem {
  path: string;
  explanation: string;
  label: string;
}

export interface RepoFlowStep {
  step: string;
  files: string[];
}

export interface RepoGlossaryItem {
  term: string;
  meaning: string;
}

export interface RepositoryResult {
  status: string;
  reason?: string;
  source_url: string | null;
  files?: string[];
  overview?: string;
  reading_order?: string[];
  file_guide?: RepoFileGuideItem[];
  flow?: RepoFlowStep[];
  glossary?: RepoGlossaryItem[];
  beginner_checklist?: string[];
}

// The label the model gave an architecture item. "recommended" is a suggestion, not from the source.
export type ClaimLabel = "observed" | "inferred" | "unknown" | "recommended";

export interface ModelEvidence {
  evidence_id: string;
  source_type: string;
  description: string;
  source_reference: string;
}

export interface ModelFeature {
  feature_id: string;
  name: string;
  description: string;
  claim_type: ClaimLabel;
  evidence_ids: string[];
  confidence: number;
}

export interface ModelComponent {
  component_id: string;
  name: string;
  description?: string;
  claim_type?: ClaimLabel;
  evidence_ids?: string[];
}

export interface ApplicationModelResult {
  app_name: string;
  features?: ModelFeature[];
  components?: ModelComponent[];
  evidence?: ModelEvidence[];
}

export interface AnalysisResult {
  app_name: string;
  summary: string;
  features: string[];
  status: string;
  note: string;
  application_model?: ApplicationModelResult | null;
}

export interface SecurityConcern {
  title: string;
  source: string;
  label: string;
  why_it_matters: string;
  beginner_action: string;
}

export interface EdgeCase {
  case: string;
  source: string;
  label: string;
  why_it_matters: string;
}

export interface SecurityResult {
  status: string;
  disclaimer?: string;
  concerns?: SecurityConcern[];
  edge_cases?: EdgeCase[];
}

export interface ValidationResult {
  passed: boolean;
  checks_run?: number;
  problems: string[];
  error?: string;
}

// Users, journeys and business rules. The counts shape is not yet checked against live output.
export interface JourneyItem {
  kind: string;
  text: string;
  label: string;
  source: string;
}

export interface JourneysResult {
  status: string;
  items?: JourneyItem[];
  counts?: Record<string, number>;
  dropped?: number;
}

// Text read from screenshots. The item keys are checked against the screenshot agent output in a later step.
export interface ScreenshotItem {
  text: string;
  label: string;
  source: string;
}

export interface ScreenshotsResult {
  status: string;
  count: number;
  items: ScreenshotItem[];
  problems: string[];
}

// One Mermaid diagram. The label is always "inferred": the model drew it from the sources.
export interface DiagramItem {
  kind: string;
  title: string;
  mermaid: string;
  label: string;
  note: string;
}

export interface DiagramsResult {
  status: string;
  items: DiagramItem[];
  problems: string[];
}

export interface AgentAnalysisResult {
  app_name: string;
  status: string;
  provider: { name: string; model: string };
  trace: AgentTraceItem[];
  website: WebsiteResult | null;
  repository: RepositoryResult | null;
  analysis: AnalysisResult | null;
  security: SecurityResult | null;
  validation: ValidationResult | null;
  journeys?: JourneysResult | null;
  screenshots?: ScreenshotsResult | null;
  diagrams?: DiagramsResult | null;
}

export interface SavedRunSummary {
  id: number;
  app_name: string;
  status: string;
  created_at: number;
}

export interface AgentAnalysisInput {
  appName: string;
  description: string;
  websiteUrl: string;
  repoUrl: string;
}

export interface AgentAnalysisFormInput extends AgentAnalysisInput {
  screenshots: File[];
}

export type ReportFormat = "markdown" | "json" | "manifest";

const REPORT_FILES: Record<ReportFormat, { path: string; fileName: string }> = {
  markdown: { path: "markdown", fileName: "report.md" },
  json: { path: "json", fileName: "analysis.json" },
  manifest: { path: "manifest", fileName: "manifest.json" },
};

function requireToken(): string {
  const token = getStoredToken();
  if (!token) {
    throw new Error("Please log in first.");
  }
  return token;
}

async function readError(response: Response): Promise<string> {
  let message = `The request failed with status ${response.status}.`;
  try {
    const data: unknown = await response.json();
    if (typeof data === "object" && data !== null && "detail" in data && typeof data.detail === "string") {
      message = data.detail;
    }
  } catch {
    // Keep the default message when the error body is not JSON.
  }
  return message;
}

async function readAnalysisResponse(response: Response): Promise<AgentAnalysisResult> {
  if (!response.ok) {
    throw new Error(await readError(response));
  }
  return (await response.json()) as AgentAnalysisResult;
}

export async function runAgentAnalysis(input: AgentAnalysisInput): Promise<AgentAnalysisResult> {
  const token = requireToken();
  const body: Record<string, string> = {
    app_name: input.appName,
    description: input.description,
  };
  if (input.websiteUrl.trim()) {
    body.website_url = input.websiteUrl.trim();
  }
  if (input.repoUrl.trim()) {
    body.repo_url = input.repoUrl.trim();
  }
  const response = await fetch(`${AGENT_API_BASE_URL}/api/v1/agent-analyses`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(body),
  });
  return readAnalysisResponse(response);
}

// Sends the form with screenshots as multipart data. The browser sets the Content-Type header itself.
export async function runAgentAnalysisForm(input: AgentAnalysisFormInput): Promise<AgentAnalysisResult> {
  const token = requireToken();
  const form = new FormData();
  form.append("app_name", input.appName);
  form.append("description", input.description);
  if (input.websiteUrl.trim()) {
    form.append("website_url", input.websiteUrl.trim());
  }
  if (input.repoUrl.trim()) {
    form.append("repo_url", input.repoUrl.trim());
  }
  for (const file of input.screenshots.slice(0, MAX_SCREENSHOTS)) {
    form.append("screenshots", file);
  }
  const response = await fetch(`${AGENT_API_BASE_URL}/api/v1/agent-analyses/form`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  });
  return readAnalysisResponse(response);
}

export async function fetchSavedRuns(): Promise<SavedRunSummary[]> {
  const token = requireToken();
  const response = await fetch(`${AGENT_API_BASE_URL}/api/v1/agent-runs`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    throw new Error(await readError(response));
  }
  return (await response.json()) as SavedRunSummary[];
}

export async function fetchSavedRun(runId: number): Promise<AgentAnalysisResult> {
  const token = requireToken();
  const response = await fetch(`${AGENT_API_BASE_URL}/api/v1/agent-runs/${runId}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return readAnalysisResponse(response);
}

// Asks the server to format a finished result, then saves the file in the browser.
// No AI call is made, so a download uses no Gemini quota.
export async function downloadAgentReport(format: ReportFormat, result: AgentAnalysisResult): Promise<void> {
  const token = requireToken();
  const response = await fetch(`${AGENT_API_BASE_URL}/api/v1/agent-reports/${REPORT_FILES[format].path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(result),
  });
  if (!response.ok) {
    throw new Error(await readError(response));
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = REPORT_FILES[format].fileName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}