import type { AnalysisResult, ApplicationModelResult, ClaimLabel } from "./agentApi";

const LABEL_TEXT: Record<ClaimLabel, string> = {
  observed: "observed",
  inferred: "inferred",
  unknown: "unknown",
  recommended: "recommended (not from the source)",
};

function labelText(claim: ClaimLabel | undefined): string {
  return claim ? LABEL_TEXT[claim] : LABEL_TEXT.inferred;
}

function LabelTag({ claim }: { claim: ClaimLabel | undefined }) {
  return <span className="agent-label">{labelText(claim)}</span>;
}

function sourceNames(ids: string[] | undefined, model: ApplicationModelResult): string {
  const list = ids ?? [];
  if (list.length === 0) {
    return "none listed";
  }
  const evidence = model.evidence ?? [];
  const names = list.map((id) => {
    const match = evidence.find((item) => item.evidence_id === id);
    return match?.source_reference || id;
  });
  return names.join("; ");
}

export function ArchitectureItems({ analysis }: { analysis: AnalysisResult }) {
  const model = analysis.application_model;

  if (!model) {
    return (
      <>
        <p className="agent-empty">The model did not return labelled items. Feature names are shown without labels.</p>
        {analysis.features.length > 0 && (
          <ul className="agent-list">
            {analysis.features.map((feature, index) => (
              <li key={index}>{feature}</li>
            ))}
          </ul>
        )}
      </>
    );
  }

  const features = model.features ?? [];
  const components = model.components ?? [];

  return (
    <>
      <p className="agent-source">
        observed = read from a file or page. inferred = the agent's conclusion. unknown = not enough evidence.
        recommended = a suggestion, not from the source.
      </p>

      <h4>Features</h4>
      {features.length === 0 ? (
        <p className="agent-empty">No features were listed.</p>
      ) : (
        <ul className="agent-list">
          {features.map((feature, index) => (
            <li key={`${feature.feature_id}-${index}`}>
              <LabelTag claim={feature.claim_type} /> <strong>{feature.name}</strong>
              {feature.description ? `: ${feature.description}` : ""}
              <div className="agent-source">Source: {sourceNames(feature.evidence_ids, model)}</div>
            </li>
          ))}
        </ul>
      )}

      <h4>Components</h4>
      {components.length === 0 ? (
        <p className="agent-empty">No components were listed.</p>
      ) : (
        <ul className="agent-list">
          {components.map((component, index) => (
            <li key={`${component.component_id}-${index}`}>
              <LabelTag claim={component.claim_type} /> <strong>{component.name}</strong>
              {component.description ? `: ${component.description}` : ""}
              <div className="agent-source">Source: {sourceNames(component.evidence_ids, model)}</div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}