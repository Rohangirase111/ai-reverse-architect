import { useState } from "react";
import {
  AlertTriangle,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  Plus,
  Settings,
  X,
  ArrowLeft,
} from "lucide-react";
import "./App.css";
import { fetchSavedRun, type AgentAnalysisResult } from "./agentApi";
import { DashboardPage } from "./DashboardPage";
import { NewReportPage } from "./NewReportPage";
import { ReportPage } from "./ReportPage";

type Page = "dashboard" | "new-report" | "report" | "settings";

const pageLabels: Record<Page, string> = {
  dashboard: "Dashboard",
  "new-report": "New report",
  report: "Report",
  settings: "Settings",
};

type AppProps = {
  onSignOut: () => void;
};

function App({ onSignOut }: AppProps) {
  const [page, setPage] = useState<Page>("dashboard");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [dashboardKey, setDashboardKey] = useState(0);
  const [report, setReport] = useState<AgentAnalysisResult | null>(null);
  const [error, setError] = useState("");

  function navigate(nextPage: Page) {
    setPage(nextPage);
    setMobileMenu(false);
    setError("");
    if (nextPage === "dashboard") {
      // A new key makes the dashboard load the saved runs again.
      setDashboardKey((current) => current + 1);
    }
  }

  async function openRun(runId: number) {
    setError("");
    try {
      const run = await fetchSavedRun(runId);
      if (run.status === "failed" || !run.trace) {
        setError("This run failed, so there is no report to open.");
        return;
      }
      setReport(run);
      setPage("report");
      setMobileMenu(false);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "The report could not be opened.",
      );
    }
  }

  function handleReportReady(result: AgentAnalysisResult) {
    setReport(result);
    setError("");
    setPage("report");
    setMobileMenu(false);
  }

  const navigation = [
    { id: "dashboard" as Page, label: "Dashboard", icon: LayoutDashboard },
    { id: "new-report" as Page, label: "New report", icon: Plus },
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
              </button>
            );
          })}
        </nav>
        <div className="sidebar-bottom">
          <button className="nav-item" onClick={onSignOut}>
            <LogOut size={18} />
            <span>Log out</span>
          </button>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            {page !== "dashboard" && (
              <button
                className="icon-button"
                onClick={() => navigate("dashboard")}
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
              Workspace <span>/</span> <strong>{pageLabels[page]}</strong>
            </div>
          </div>
        </header>
        <div className="content">
          {error && (
            <div className="message error-message">
              <AlertTriangle size={16} /> {error}
            </div>
          )}
          {page === "dashboard" && (
            <DashboardPage
              refreshKey={dashboardKey}
              onNewReport={() => navigate("new-report")}
              onOpenRun={openRun}
              onSignOut={onSignOut}
            />
          )}
          {page === "new-report" && (
            <NewReportPage
              onBack={() => navigate("dashboard")}
              onDone={handleReportReady}
            />
          )}
          {page === "report" && report && (
            <ReportPage
              result={report}
              onBack={() => navigate("dashboard")}
            />
          )}
          {page === "settings" && <SettingsPage onSignOut={onSignOut} />}
        </div>
      </main>
    </div>
  );
}

function PageHeading({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
    </div>
  );
}

function SettingsPage({ onSignOut }: { onSignOut: () => void }) {
  return (
    <>
      <PageHeading
        eyebrow="ACCOUNT"
        title="Settings"
        description="Your account, your data and the limits of this tool."
      />
      <section className="panel settings-panel">
        <h3>Your account</h3>
        <p>
          Reports you create are saved to this account only. Other accounts
          cannot see them.
        </p>
        <button className="secondary-button" onClick={onSignOut}>
          <LogOut size={17} /> Log out
        </button>
        <div className="settings-divider" />
        <h3>What is stored</h3>
        <p>
          Your email address, display name, a hashed password, your sign-in
          session and your saved reports. Website text and public GitHub files
          you analyse may be sent to Google Gemini. Screenshot files are not
          kept, but the text the model read from them is kept in the saved
          report.
        </p>
        <div className="settings-divider" />
        <h3>Limits</h3>
        <p>
          Each new report uses your daily run quota. Failed runs count too.
          Only public website text and public GitHub files are read. Login
          pages, private repositories and CAPTCHA pages are not read.
        </p>
        <p>
          Deleting your account or your data inside the app is not built yet.
          See PRIVACY.md in the project.
        </p>
      </section>
    </>
  );
}

export default App;