import { useEffect, useRef, useState } from "react";
import mermaid from "mermaid";
import "./MermaidDiagram.css";

mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: "dark" });

type MermaidDiagramProps = {
  code: string;
  title: string;
  label: string;
  note?: string;
};

// Each drawing needs its own element id that Mermaid has not used before.
let diagramCounter = 0;

export function MermaidDiagram({ code, title, label, note }: MermaidDiagramProps) {
  const canvasRef = useRef<HTMLDivElement>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    diagramCounter += 1;
    const elementId = `mermaid-diagram-${diagramCounter}`;

    mermaid
      .render(elementId, code)
      .then(({ svg }) => {
        if (!cancelled && canvasRef.current) {
          canvasRef.current.innerHTML = svg;
          setError(null);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "This diagram could not be drawn.");
        }
      });

    return () => {
      cancelled = true;
    };
  }, [code]);

  return (
    <figure className="mermaid-figure">
      <figcaption className="mermaid-caption">
        <span>{title}</span>
        <span className="mermaid-label">{label}</span>
      </figcaption>
      {note ? <p className="mermaid-note">{note}</p> : null}
      {error ? (
        <div className="mermaid-error">
          <p>This diagram could not be drawn. The source is shown below so it can still be checked.</p>
          <pre>{code}</pre>
        </div>
      ) : null}
      <div ref={canvasRef} className="mermaid-canvas" />
    </figure>
  );
}