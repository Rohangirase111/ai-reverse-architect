import type { ReactNode } from "react";
import { EmptyNote } from "./ReportParts";

export type GeneratedDataModel = {
  found: boolean;
  message: string;
  tables: string[];
  relations: { parent: string; child: string; column: string }[];
  mermaid: string | null;
};

export type GeneratedEndpoints = {
  items: { method: string; path: string }[];
  message: string | null;
  note: string;
};

export type GeneratedBuildGuide = {
  steps: string[];
  note: string;
};

export type GeneratedSections = {
  sequence?: { mermaid: string | null; message: string | null; source?: string };
  state?: { mermaid: string | null; message: string | null; source?: string };
  data_model?: GeneratedDataModel;
  api_endpoints?: GeneratedEndpoints;
  build_guide?: GeneratedBuildGuide;
};

type WithGenerated = { generated?: GeneratedSections | null };

export function generatedOf(result: object): GeneratedSections | undefined {
  return (result as WithGenerated).generated ?? undefined;
}

const OLD_RUN_TEXT = "This run was saved before this section was added. Run a new analysis to see it.";

export function renderTableSummary(block: GeneratedDataModel | undefined): ReactNode {
  if (!block) {
    return <EmptyNote>{OLD_RUN_TEXT}</EmptyNote>;
  }
  return (
    <>
      <p>{block.message}</p>
      <p className="ra-muted">Source: CREATE TABLE statements in the files that were read. No table is added that was not in those files.</p>
      {block.tables.length > 0 && <p>Tables: {block.tables.join(", ")}.</p>}
      {block.relations.length > 0 && (
        <ul className="ra-list">
          {block.relations.map((relation, index) => (
            <li key={index}>
              {relation.parent} to {relation.child} (linked by column {relation.column})
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

export function renderEndpointList(block: GeneratedEndpoints | undefined): ReactNode {
  if (!block) {
    return <EmptyNote>{OLD_RUN_TEXT}</EmptyNote>;
  }
  return (
    <>
      <p className="ra-muted">{block.note}</p>
      {block.items.length === 0 ? (
        <EmptyNote>{block.message ?? "No route was found in the files that were read."}</EmptyNote>
      ) : (
        <ul className="ra-list">
          {block.items.map((item) => (
            <li key={`${item.method} ${item.path}`}>
              <strong>{item.method}</strong> {item.path}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

export function renderBuildGuide(block: GeneratedBuildGuide | undefined): ReactNode {
  if (!block) {
    return <EmptyNote>{OLD_RUN_TEXT}</EmptyNote>;
  }
  return (
    <>
      <p className="ra-muted">{block.note}</p>
      <ol className="ra-list">
        {block.steps.map((step, index) => (
          <li key={index}>{step}</li>
        ))}
      </ol>
    </>
  );
}