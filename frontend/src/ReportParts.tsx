import "./ReportUi.css";
import type { ReactNode } from "react";

export type ItemLabel = "observed" | "inferred" | "unknown" | "recommended";

const ITEM_LABELS: readonly ItemLabel[] = ["observed", "inferred", "unknown", "recommended"];

const LABEL_TEXT: Record<ItemLabel, string> = {
  observed: "Observed in the source",
  inferred: "Inferred by the model",
  unknown: "Unknown, not verified",
  recommended: "Recommended (not from the source)",
};

function isItemLabel(value: string): value is ItemLabel {
  return (ITEM_LABELS as readonly string[]).includes(value);
}

// Shows one label as a short tag. A missing or unknown label is shown as unverified.
export function LabelTag({ label }: { label: string | undefined }) {
  if (label && isItemLabel(label)) {
    const tone = label === "observed" ? "ra-tag-observed" : label === "inferred" ? "ra-tag-inferred" : "ra-tag-muted";
    return <span className={`ra-tag ${tone}`}>{LABEL_TEXT[label]}</span>;
  }
  return <span className="ra-tag ra-tag-muted">Label missing (treat as unverified)</span>;
}

// Honest empty message. Use this instead of showing a blank or a dash.
export function EmptyNote({ children }: { children: ReactNode }) {
  return <p className="ra-empty">{children}</p>;
}

export function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="ra-card">
      <h2>{title}</h2>
      {children}
    </section>
  );
}