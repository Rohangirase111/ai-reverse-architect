import "./ReportUi.css";
import { LabelTag } from "./ReportParts";

type LandingPageProps = {
  onSignIn: () => void;
  onCreateAccount: () => void;
};

// Public first page. It explains the product, the labels and the limits before anyone signs in.
export function LandingPage({ onSignIn, onCreateAccount }: LandingPageProps) {
  return (
    <main className="ra-page">
      <div className="ra-wrap">
        <header className="ra-top">
          <span className="ra-brand">AI Reverse Architect</span>
          <div className="ra-actions">
            <button type="button" className="ra-ghost" onClick={onSignIn}>
              Sign in
            </button>
            <button type="button" className="ra-primary" onClick={onCreateAccount}>
              Create account
            </button>
          </div>
        </header>

        <section className="ra-hero">
          <h1>Understand a software project from its public website and public GitHub code</h1>
          <p>
            Enter an app name, a public website URL, a public GitHub repository URL, or both.
            Six AI agents read the public content, check each other's work, and write a software
            design report with diagrams, labels and sources. You can download the report as a
            print-to-PDF page, Markdown or JSON.
          </p>
        </section>

        <div className="ra-grid">
          <section className="ra-card">
            <h2>What the report contains</h2>
            <ul className="ra-list">
              <li>An overview and feature list</li>
              <li>Users, journeys and business rules</li>
              <li>Architecture, agent flow, state, sequence, data model, tech stack and use case diagrams</li>
              <li>Security and edge cases</li>
              <li>Validation results and sources for each item</li>
            </ul>
          </section>

          <section className="ra-card">
            <h2>How to read the labels</h2>
            <ul className="ra-list">
              <li><LabelTag label="observed" /> stated in the source you gave.</li>
              <li><LabelTag label="inferred" /> the model's reading. Check it against the code.</li>
              <li><LabelTag label="unknown" /> not found in the sources.</li>
              <li><LabelTag label="recommended" /> a suggestion, not from the source.</li>
            </ul>
            <p className="ra-muted">
              Security items are shown as "potential concern, not verified". They are not a penetration test.
            </p>
          </section>

          <section className="ra-card">
            <h2>Limits</h2>
            <ul className="ra-list">
              <li>Only public content is read: public websites and public GitHub repositories.</li>
              <li>Login pages, CAPTCHAs and private repositories are not read.</li>
              <li>The report is written by AI and can be wrong. Check it before you rely on it.</li>
              <li>Each account has a daily run limit. Failed runs count towards it.</li>
              <li>The live server sleeps when idle. The first load can take up to a minute.</li>
            </ul>
          </section>

          <section className="ra-card">
            <h2>Your data</h2>
            <ul className="ra-list">
              <li>Stored: your account email, display name and your saved reports.</li>
              <li>Website text, repository text and screenshots you send may be processed by Google Gemini.</li>
              <li>You cannot delete your data inside the app yet. The privacy notice explains this.</li>
              <li className="ra-warning">Do not enter private or confidential material.</li>
            </ul>
            <p className="ra-muted">A demo account is listed in the README.</p>
          </section>
        </div>
      </div>
    </main>
  );
}