import { useEffect, useState } from "react";
import mermaid from "mermaid";
import { LabelTag } from "./ReportParts";

mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: "dark" });

let diagramCount = 0;

type DiagramViewProps = {
  code: string;
  title: string;
  label: string;
  note: string;
};

// Draws one Mermaid diagram in the browser. The label and the note always show with it.
export function DiagramView({ code, title, label, note }: DiagramViewProps) {
  const [svg, setSvg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    diagramCount += 1;
    const elementId = `ra-diagram-${diagramCount}`;
    mermaid
      .render(elementId, code)
      .then(({ svg: rendered }) => {
        if (active) {
          setSvg(rendered);
          setError("");
        }
      })
      .catch(() => {
        if (active) {
          setSvg("");
          setError("This diagram could not be drawn. The Mermaid text is shown below.");
        }
      });
    return () => {
      active = false;
    };
  }, [code]);

  return (
    <div className="ra-diagram">
      <h3>{title}</h3>
      <div>
        <LabelTag label={label} />
      </div>
      <p className="ra-muted">{note}</p>
      {error ? (
        <>
          <p className="ra-warning">{error}</p>
          <pre className="ra-code">{code}</pre>
        </>
      ) : svg ? (
        <div className="ra-svg" dangerouslySetInnerHTML={{ __html: svg }} />
      ) : (
        <p className="ra-muted">Drawing diagram...</p>
      )}
    </div>
  );
}