import { getStoredToken } from "./api";

const AGENT_API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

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
}

export interface AgentAnalysisInput {
  appName: string;
  description: string;
  websiteUrl: string;
  repoUrl: string;
}

export async function runAgentAnalysis(input: AgentAnalysisInput): Promise<AgentAnalysisResult> {
  const token = getStoredToken();
  if (!token) {
    throw new Error("Please log in to run an agent analysis.");
  }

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

  if (!response.ok) {
    let message = `The analysis failed with status ${response.status}.`;
    try {
      const data: unknown = await response.json();
      if (typeof data === "object" && data !== null && "detail" in data && typeof data.detail === "string") {
        message = data.detail;
      }
    } catch {
      // Keep the default message when the error body is not JSON.
    }
    throw new Error(message);
  }

  return (await response.json()) as AgentAnalysisResult;
}