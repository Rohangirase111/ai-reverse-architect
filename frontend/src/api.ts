
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export type EvidenceSourceType =
  | "screenshot"
  | "description"
  | "repository"
  | "website"
  | "figma"
  | "api_specification"
  | "other";

export type ClaimType = "observed" | "inferred" | "recommended" | "unknown";

export type EvidenceRecord = {
  evidence_id: string;
  source_type: EvidenceSourceType;
  description: string;
  source_reference?: string | null;
};

export type EvidenceUploadResponse = {
  app_name: string;
  description: string;
  evidence_count: number;
  evidence: EvidenceRecord[];
  message: string;
};

export type EvidenceClaim = {
  claim_id: string;
  subject: string;
  predicate: string;
  value: string;
  claim_type: "observed" | "inferred" | "recommended" | "unknown";
  evidence_ids: string[];
  confidence: number | null;
  confidence_rationale: string | null;
};

export type Contradiction = {
  contradiction_id: string;
  claim_ids: string[];
  description: string;
  severity: "low" | "medium" | "high";
};

export type UnresolvedQuestion = {
  question_id: string;
  question: string;
  related_claim_ids: string[];
  reason: string | null;
};

export type ReconciliationReport = {
  claims: EvidenceClaim[];
  contradictions: Contradiction[];
  unresolved_questions: UnresolvedQuestion[];
  total_claims: number;
  supported_claims: number;
  unsupported_claims: number;
  evidence_coverage: number;
};

export type ApplicationFeature = {
  feature_id: string;
  name: string;
  description: string;
  claim_type: ClaimType;
  evidence_ids: string[];
  confidence: number | null;
};

export type ApplicationComponent = {
  component_id: string;
  name: string;
  description?: string | null;
  component_type?: string | null;
  evidence_ids: string[];
};

export type ApplicationScreen = {
  screen_id: string;
  name: string;
  purpose?: string | null;
  evidence_ids: string[];
  confidence: number | null;
};

export type ApplicationWorkflowStep = {
  step_id: string;
  order: number;
  action: string;
  screen_ids: string[];
  evidence_ids: string[];
};

export type ApplicationWorkflow = {
  workflow_id: string;
  name: string;
  description?: string | null;
  actor_role_ids: string[];
  steps: ApplicationWorkflowStep[];
  evidence_ids: string[];
  confidence: number | null;
};

export type ApplicationDataEntity = {
  entity_id: string;
  name: string;
  description?: string | null;
  attributes: string[];
  evidence_ids: string[];
  confidence: number | null;
};

export type ApplicationDataRelationship = {
  source_entity_id: string;
  target_entity_id: string;
  relationship_type: string;
  description?: string | null;
  evidence_ids: string[];
};

export type ApplicationModel = {
  app_name: string;
  purpose?: string | null;
  technologies: string[];
  features: ApplicationFeature[];
  components: ApplicationComponent[];
  evidence: EvidenceRecord[];
  relationships: Array<{
    source_id: string;
    target_id: string;
    relationship_type: string;
    description?: string | null;
  }>;
  uncertainties: string[];
  screens: ApplicationScreen[];
  user_roles: Array<{
    role_id: string;
    name: string;
    description?: string | null;
    evidence_ids: string[];
    confidence: number | null;
  }>;
  workflows: ApplicationWorkflow[];
  data_entities: ApplicationDataEntity[];
  data_relationships: ApplicationDataRelationship[];
  reconciliation: ReconciliationReport | null;
};

export type AnalysisApiResponse = {
  app_name: string;
  summary: string;
  features: string[];
  status: string;
  note: string;
  application_model: ApplicationModel | null;
};

async function getErrorMessage(response: Response): Promise<string> {
  try {
    const body = await response.json();

    if (typeof body.detail === "string") {
      return body.detail;
    }

    if (Array.isArray(body.detail)) {
      return body.detail
        .map((item: { msg?: string }) => item.msg || "Invalid request")
        .join(", ");
    }
  } catch {
    // Use the HTTP status message.
  }

  return `Request failed (${response.status}).`;
}

export async function checkBackendHealth(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/health`);
    return response.ok;
  } catch {
    return false;
  }
}

export async function uploadEvidence(
  appName: string,
  description: string,
  screenshots: File[],
): Promise<EvidenceUploadResponse> {
  const formData = new FormData();

  formData.append("app_name", appName);
  formData.append("description", description);

  screenshots.forEach((file) => {
    formData.append("screenshots", file);
  });

  const response = await fetch(`${API_BASE_URL}/api/v1/evidence`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await getErrorMessage(response));
  }

  return response.json() as Promise<EvidenceUploadResponse>;
}

export async function analyzeApplication(
  appName: string,
  description: string,
  evidence: EvidenceRecord[],
): Promise<AnalysisApiResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/analyses`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      app_name: appName,
      description,
      evidence,
    }),
  });

  if (!response.ok) {
    throw new Error(await getErrorMessage(response));
  }

  return response.json() as Promise<AnalysisApiResponse>;
}
