import { useEffect, useState } from "react";

import {
  Link,
  useNavigate
} from "react-router-dom";

import {
  Activity,
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  CircleCheck,
  Download,
  FileText,
  FlaskConical,
  GitFork,
  History,
  LoaderCircle,
  MessageSquare,
  Plug,
  RefreshCw,
  Search,
  ShieldCheck,
  Trash2,
  User
} from "lucide-react";

import { motion } from "framer-motion";

import { apiRequest } from "../services/api";
import { exportReportPdf } from "../services/reportPdf";

import ControlledResearch from "./ControlledResearch";
import "../styles/management.css";


function PageHeading({ title, description, children }) {

  return (
    <div className="dm-page-heading">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {children}
    </div>
  );

}


function ErrorBox({ message, retry }) {

  if (!message) return null;

  return (
    <div className="dm-error">
      <CircleAlert size={21} />
      {message}
      {retry && <button onClick={retry}>Retry</button>}
    </div>
  );

}


function EmptyState({ title, description, icon: Icon = FileText }) {

  return (
    <div className="dm-empty-state">
      <div className="dm-empty-icon">
        <Icon size={32} />
      </div>
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );

}


function LoadingState() {

  return (
    <div className="dm-loading-inline">
      <LoaderCircle size={23} className="dm-spin" />
      Loading workspace data...
    </div>
  );

}


function formatDate(value) {

  if (!value) return "—";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleDateString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric"
      });

}


function humanize(value) {

  return String(value)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

}


function repositoryName(url) {

  return String(url || "")
    .replace(/\/$/, "")
    .split("/")
    .slice(-2)
    .join("/");

}


function getId(item) {

  return item.id || item.job_id;

}


function StatusBadge({ status }) {

  return (
    <span className={`dm-job-status dm-job-${status}`}>
      <span />
      {status || "Unknown"}
    </span>
  );

}


function useWorkspaceData(endpoint, refresh) {

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const navigate = useNavigate();

  useEffect(() => {

    let cancelled = false;

    async function load() {

      setLoading(true);
      setError("");

      try {

        const response = await apiRequest(endpoint);

        if (!cancelled) setData(response);

      } catch (err) {

        if (cancelled) return;

        if (err.status === 401 || err.status === 422) {

          navigate("/login", { replace: true });
          return;

        }

        setError(err.message || "Unable to retrieve data.");

      } finally {

        if (!cancelled) setLoading(false);

      }

    }

    load();

    return () => {
      cancelled = true;
    };

  }, [endpoint, refresh, navigate]);

  return { data, loading, error };

}


function Pagination({ page, pages, loading, onChange }) {

  return (
    <div className="dm-pagination">

      <button
        className="dm-secondary-btn"
        disabled={page <= 1 || loading}
        onClick={() => onChange(page - 1)}
      >
        <ChevronLeft size={18} />
        Previous
      </button>

      <span>Page {page} of {Math.max(1, pages)}</span>

      <button
        className="dm-secondary-btn"
        disabled={page >= pages || loading}
        onClick={() => onChange(page + 1)}
      >
        Next
        <ChevronRight size={18} />
      </button>

    </div>
  );

}


async function deleteAnalysis(id) {

  const cookie = document.cookie
    .split("; ")
    .find((item) => item.startsWith("csrf_access_token="));

  const csrfToken = cookie
    ? decodeURIComponent(
        cookie.substring("csrf_access_token=".length)
      )
    : "";

  const response = await fetch(`/api/history/${id}`, {

    method: "DELETE",

    credentials: "include",

    headers: {
      "X-CSRF-TOKEN": csrfToken
    }

  });

  if (!response.ok) {

    const data = await response.json().catch(() => ({}));

    throw new Error(
      data.error ||
      data.message ||
      "Unable to delete analysis."
    );

  }

}


/* ANALYSIS HISTORY */

export function HistoryPage() {

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [refresh, setRefresh] = useState(0);
  const [actionError, setActionError] = useState("");
  const [deleting, setDeleting] = useState(null);

  const { data, loading, error } = useWorkspaceData(
    `/api/history?page=${page}`,
    refresh
  );

  const analyses = Array.isArray(data?.analyses)
    ? data.analyses
    : [];

  const filtered = analyses.filter((item) => {

    const matchesSearch = `
      ${item.decision || ""}
      ${item.repository || ""}
    `.toLowerCase().includes(search.toLowerCase());

    const matchesStatus =
      status === "all" || item.status === status;

    return matchesSearch && matchesStatus;

  });


  async function handleDelete(item) {

    const id = getId(item);

    if (!id || deleting) return;

    if (!window.confirm(
      "Permanently delete this analysis and its saved report?"
    )) return;

    setDeleting(id);
    setActionError("");

    try {

      await deleteAnalysis(id);

      if (analyses.length === 1 && page > 1) {

        setPage((value) => value - 1);

      }

      setRefresh((value) => value + 1);

    } catch (err) {

      setActionError(err.message);

    } finally {

      setDeleting(null);

    }

  }


  return (

    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >

      <PageHeading
        title="Analysis history"
        description="Review and manage your engineering decisions."
      >

        <Link to="/dashboard/new" className="dm-primary-btn">
          New analysis
          <ArrowUpRight size={19} />
        </Link>

      </PageHeading>


      <div className="mg-toolbar">

        <div className="mg-search">
          <Search size={21} />
          <input
            placeholder="Search analyses on this page..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>

        <select
          className="mg-select"
          value={status}
          onChange={(event) => setStatus(event.target.value)}
        >
          <option value="all">All statuses</option>
          <option value="completed">Completed</option>
          <option value="processing">Processing</option>
          <option value="queued">Queued</option>
          <option value="failed">Failed</option>
        </select>

        <button
          className="dm-secondary-btn"
          onClick={() => setRefresh((value) => value + 1)}
        >
          <RefreshCw size={18} />
          Refresh
        </button>

      </div>


      <ErrorBox
        message={error}
        retry={() => setRefresh((value) => value + 1)}
      />

      <ErrorBox message={actionError} />


      <section className="dm-panel">

        <div className="dm-panel-header">

          <div>
            <h3>Saved analyses</h3>
            <p>{data?.total ?? 0} total analyses</p>
          </div>

          <History size={23} />

        </div>


        {loading ? (

          <LoadingState />

        ) : !error && filtered.length === 0 ? (

          <EmptyState
            title="No matching analyses"
            description="Submit a new engineering decision or change the filters."
            icon={History}
          />

        ) : !error && (

          <div className="dm-table-container">

            <table className="dm-table mg-table">

              <thead>
                <tr>
                  <th>Engineering decision</th>
                  <th>Repository</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>

                {filtered.map((item, index) => {

                  const id = getId(item);

                  const active = ["queued", "processing"]
                    .includes(item.status);

                  return (

                    <tr key={id || index}>

                      <td className="dm-decision-cell">
                        {item.decision}
                      </td>

                      <td>
                        {repositoryName(item.repository)}
                      </td>

                      <td>
                        <StatusBadge status={item.status} />
                      </td>

                      <td>
                        {formatDate(item.created_at)}
                      </td>

                      <td>

                        <div className="mg-table-actions">

                          {id && (

                            <Link
                              to={`/dashboard/analysis/${id}`}
                              className="dm-table-link"
                              title="Open analysis"
                            >
                              <ArrowUpRight size={19} />
                            </Link>

                          )}

                          <button
                            className="mg-delete"
                            disabled={!id || active || deleting === id}
                            onClick={() => handleDelete(item)}
                            title="Delete analysis"
                            aria-label="Delete analysis"
                          >
                            {deleting === id
                              ? <LoaderCircle size={18} className="dm-spin" />
                              : <Trash2 size={18} />}
                          </button>

                        </div>

                      </td>

                    </tr>

                  );

                })}

              </tbody>

            </table>

          </div>

        )}

      </section>


      {!error && (

        <Pagination
          page={page}
          pages={data?.pages || 1}
          loading={loading}
          onChange={setPage}
        />

      )}

    </motion.div>

  );

}


/* REPORT LIBRARY */

export function ReportLibraryPage() {

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [refresh, setRefresh] = useState(0);
  const [exporting, setExporting] = useState(null);
  const [actionError, setActionError] = useState("");

  const { data, loading, error } = useWorkspaceData(
    `/api/history?page=${page}`,
    refresh
  );

  const reports = (data?.analyses || []).filter((item) =>

    item.status === "completed" &&

    `${item.decision || ""} ${item.repository || ""}`
      .toLowerCase()
      .includes(search.toLowerCase())

  );


  async function downloadPdf(item) {

    const id = getId(item);

    if (!id || exporting) return;

    setExporting(id);
    setActionError("");

    try {

      const response = await apiRequest(`/api/reports/${id}`);

      const result = response.result || response;

      exportReportPdf(result, id, item);

    } catch (err) {

      setActionError(err.message || "PDF export failed.");

    } finally {

      setExporting(null);

    }

  }


  return (

    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >

      <PageHeading
        title="Engineering reports"
        description="Access and export completed engineering decision reports."
      />


      <div className="mg-toolbar">

        <div className="mg-search">
          <Search size={21} />

          <input
            placeholder="Search reports on this page..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>

        <button
          className="dm-secondary-btn"
          onClick={() => setRefresh((value) => value + 1)}
        >
          <RefreshCw size={18} />
          Refresh
        </button>

      </div>


      <ErrorBox message={error} />
      <ErrorBox message={actionError} />


      {loading ? (

        <LoadingState />

      ) : !error && reports.length === 0 ? (

        <section className="dm-panel">

          <EmptyState
            title="No completed reports on this page"
            description="Browse other history pages or run a new engineering analysis."
          />

        </section>

      ) : !error && (

        <div className="mg-report-grid">

          {reports.map((item, index) => {

            const id = getId(item);

            return (

              <article className="mg-report-card" key={id || index}>

                <div className="mg-report-top">

                  <div className="dm-module-icon">
                    <FileText size={25} />
                  </div>

                  <StatusBadge status="completed" />

                </div>


                <h2>
                  {repositoryName(item.repository)}
                </h2>

                <p className="mg-report-decision">
                  {item.decision}
                </p>


                <div className="mg-report-meta">

                  <span>{formatDate(item.created_at)}</span>

                  {item.commit_sha && (
                    <code>{item.commit_sha.slice(0, 9)}</code>
                  )}

                </div>


                {id && (

                  <div className="mg-report-actions">

                    <Link
                      to={`/dashboard/analysis/${id}`}
                      className="dm-primary-btn"
                    >
                      View report
                      <ArrowUpRight size={17} />
                    </Link>

                    <button
                      className="dm-secondary-btn"
                      disabled={exporting !== null}
                      onClick={() => downloadPdf(item)}
                    >

                      {exporting === id
                        ? <LoaderCircle size={17} className="dm-spin" />
                        : <Download size={17} />}

                      PDF

                    </button>

                    <a
                      href={`/api/reports/${id}/download`}
                      className="dm-secondary-btn"
                    >
                      Markdown
                    </a>

                  </div>

                )}

              </article>

            );

          })}

        </div>

      )}


      {!error && (

        <Pagination
          page={page}
          pages={data?.pages || 1}
          loading={loading}
          onChange={setPage}
        />

      )}

    </motion.div>

  );

}


/* RESEARCH ANALYTICS */

function StructuredData({ value }) {

  if (value == null) {

    return <span className="mg-muted">Not available</span>;

  }

  if (Array.isArray(value)) {

    return value.length ? (

      <div className="mg-data-list">

        {value.map((item, index) => (

          <div className="mg-data-item" key={index}>
            <StructuredData value={item} />
          </div>

        ))}

      </div>

    ) : <span className="mg-muted">No entries reported.</span>;

  }

  if (typeof value === "object") {

    return (

      <div className="mg-data-object">

        {Object.entries(value).map(([key, item]) => (

          <div className="mg-data-field" key={key}>

            <strong>{humanize(key)}</strong>

            <StructuredData value={item} />

          </div>

        ))}

      </div>

    );

  }

  return (

    <span>
      {typeof value === "boolean"
        ? value ? "Yes" : "No"
        : String(value)}
    </span>

  );

}


function ResearchPanel({ title, children }) {

  return (

    <section className="dm-panel mg-research-panel">

      <h2>{title}</h2>

      {children}

    </section>

  );

}


function MetricTable({ summary }) {

  const rows = Object.entries(summary || {})
    .filter(([, value]) => value?.average_metrics);

  const metrics = [
    ["precision", "Precision"],
    ["recall", "Recall"],
    ["f1_score", "F1"],
    ["reciprocal_rank", "MRR"],
    ["average_precision", "MAP"],
    ["ndcg", "nDCG"]
  ];

  if (!rows.length) {

    return <StructuredData value={summary} />;

  }


  function format(value) {

    if (value === null || value === undefined) return "—";

    const number = Number(value);

    return Number.isFinite(number)
      ? number.toFixed(3)
      : "—";

  }


  return (

    <>

      <div className="dm-table-container">

        <table className="dm-table mg-table">

          <thead>

            <tr>
              <th>Method</th>
              <th>Cases</th>

              {metrics.map(([key, label]) => (
                <th key={key}>{label}</th>
              ))}

            </tr>

          </thead>

          <tbody>

            {rows.map(([method, entry]) => (

              <tr key={method}>

                <td>{humanize(method)}</td>

                <td>{entry.evaluated_cases ?? "—"}</td>

                {metrics.map(([key]) => (

                  <td key={key}>
                    {format(entry.average_metrics[key])}
                  </td>

                ))}

              </tr>

            ))}

          </tbody>

        </table>

      </div>


      <div className="mg-metric-chart">

        <h3>F1 score comparison</h3>

        {rows.map(([method, entry]) => {

          const raw = entry.average_metrics.f1_score;

          const score = raw == null ? NaN : Number(raw);

          if (!Number.isFinite(score) || score < 0 || score > 1) {

            return null;

          }

          return (

            <div className="mg-bar-row" key={method}>

              <div className="mg-bar-label">
                <span>{humanize(method)}</span>
                <strong>{score.toFixed(3)}</strong>
              </div>

              <div className="mg-bar-track">

                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${score * 100}%` }}
                  transition={{ duration: 0.6 }}
                  className="mg-bar-fill"
                />

              </div>

            </div>

          );

        })}

      </div>

    </>

  );

}


export function ResearchPage() {

  const [refresh, setRefresh] = useState(0);

  const { data, loading, error } = useWorkspaceData(
    "/api/research/results",
    refresh
  );

  const benchmark = data?.benchmark || {};
  const ablation = data?.ablation || {};


  return (

    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >

      <PageHeading
        title="Research analytics"
        description="Evaluate retrieval quality, impact ranking and experimental performance."
      >

        <button
          className="dm-secondary-btn"
          onClick={() => setRefresh((value) => value + 1)}
        >
          <RefreshCw size={18} />
          Refresh
        </button>

      </PageHeading>


      <ErrorBox
        message={error}
        retry={() => setRefresh((value) => value + 1)}
      />


      {loading ? (

        <LoadingState />

      ) : !error && (

        <div className="mg-research-stack">
<ControlledResearch />
<h2>Earlier pilot experiment results</h2>


          <section className="mg-research-hero">

            <div className="dm-module-icon">
              <FlaskConical size={28} />
            </div>

            <h2>
              {data?.framework || "Engineering intelligence research"}
            </h2>

            <p>
              Experimental results from the Decimeth research pipeline.
              These metrics describe the evaluated dataset and do not
              establish general performance across all repositories.
            </p>

            <div className="mg-research-stage">

              <span>Research stage</span>

              <strong>
                {humanize(data?.research_stage || "Not reported")}
              </strong>

            </div>

          </section>


          <div className="mg-research-two">

            <ResearchPanel title="Methodology">
              <StructuredData value={data?.methodology} />
            </ResearchPanel>

            <ResearchPanel title="Dataset statistics">
              <StructuredData value={benchmark.dataset_statistics} />

              <div className="mg-divider" />

              <strong>Experiment status</strong>

              <p>
                {humanize(
                  benchmark.experiment_status || "Not reported"
                )}
              </p>
            </ResearchPanel>

          </div>


          <ResearchPanel title="Benchmark performance">

            <MetricTable summary={benchmark.summary} />

          </ResearchPanel>


          <ResearchPanel title="Ablation study">

            <p className="mg-muted">

              Status: {humanize(
                ablation.experiment_status || "Not reported"
              )}

            </p>

            <MetricTable summary={ablation.summary} />

          </ResearchPanel>


          <ResearchPanel title="Component effects">

            <StructuredData value={ablation.component_effects} />

          </ResearchPanel>


          <div className="mg-research-two">

            <ResearchPanel title="Benchmark limitations">
              <StructuredData value={benchmark.limitations} />
            </ResearchPanel>

            <ResearchPanel title="Ablation limitations">
              <StructuredData value={ablation.limitations} />
            </ResearchPanel>

          </div>

          {data?.generated_at && (

            <p className="mg-muted">
              Results generated: {formatDate(data.generated_at)}
            </p>

          )}

        </div>

      )}

    </motion.div>

  );

}


/* INTEGRATIONS */

export function IntegrationsPage({ user }) {

  const integrations = [

    {
      name: "GitHub",
      icon: GitFork,
      description:
        "Browse public repositories and submit repository-grounded engineering analyses.",
      status: user.github_connected ? "Connected" : "Not connected"
    },

    {
      name: "Slack",
      icon: MessageSquare,
      description:
        "Submit engineering decisions through the configured Decimeth Slack bot.",
      status: "Server-managed"
    },

    {
      name: "Microsoft Teams",
      icon: Plug,
      description:
        "Microsoft Teams integration has not been configured in this deployment.",
      status: "Unavailable"
    }

  ];


  return (

    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >

      <PageHeading
        title="Integrations"
        description="Manage access to your engineering tools and workflows."
      />


      <div className="mg-integration-grid">

        {integrations.map(({ name, icon: Icon, description, status }) => (

          <article className="mg-integration-card" key={name}>

            <div className="mg-report-top">

              <div className="mg-integration-icon">
                <Icon size={32} />
              </div>

              <span className={`mg-integration-status ${
                status === "Connected" ? "mg-connected" : ""
              }`}>
                {status}
              </span>

            </div>

            <h2>{name}</h2>

            <p>{description}</p>


            <div className="mg-integration-action">

              {name === "GitHub" ? (

                user.github_connected ? (

                  <Link
                    to="/dashboard/repositories"
                    className="dm-primary-btn"
                  >
                    Browse repositories
                    <ArrowUpRight size={18} />
                  </Link>

                ) : (

                  <a
                    href="/api/auth/github/login"
                    className="dm-primary-btn"
                  >
                    Sign in with GitHub
                    <ArrowUpRight size={18} />
                  </a>

                )

              ) : name === "Slack" ? (

                <small>
                  Connection depends on the server's Slack configuration.
                  Account-level connection status is not available.
                </small>

              ) : (

                <small>
                  Requires a compatible Microsoft account and bot configuration.
                </small>

              )}

            </div>

          </article>

        ))}

      </div>

    </motion.div>

  );

}


/* ACCOUNT SETTINGS */

export function SettingsPage({ user }) {

  return (

    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >

      <PageHeading
        title="Account settings"
        description="Your profile and authentication information."
      />


      <div className="mg-research-two">

        <section className="dm-panel mg-settings-panel">

          <h2>Profile</h2>

          <div className="mg-profile">

            {user.avatar_url ? (

              <img
                src={user.avatar_url}
                alt="Profile"
              />

            ) : (

              <div className="mg-profile-avatar">
                {(user.name || user.email || "U")
                  .charAt(0)
                  .toUpperCase()}
              </div>

            )}

            <div>

              <h2>{user.name || "Developer"}</h2>

              <p>{user.email}</p>

            </div>

          </div>


          <div className="mg-info-row">
            <span>Full name</span>
            <strong>{user.name || "Not provided"}</strong>
          </div>

          <div className="mg-info-row">
            <span>Email address</span>
            <strong>{user.email || "Not provided"}</strong>
          </div>

          <div className="mg-info-row">
            <span>Account created</span>
            <strong>{formatDate(user.created_at)}</strong>
          </div>

          <div className="mg-info-row">
            <span>Authentication provider</span>
            <strong>{humanize(user.auth_provider || "Email")}</strong>
          </div>

          <p className="mg-muted">
            Profile editing is not available in this deployment.
          </p>

        </section>


        <section className="dm-panel mg-settings-panel">

          <h2>Authentication and connections</h2>


          <div className="mg-security-item">

            <ShieldCheck size={27} />

            <div>

              <h3>Authenticated session</h3>

              <p>Your current account session is active.</p>

            </div>

            <CircleCheck size={21} />

          </div>


          <div className="mg-security-item">

            <GitFork size={27} />

            <div>

              <h3>GitHub account</h3>

              <p>

                {user.github_connected
                  ? user.github_username || "Connected"
                  : "Not connected"}

              </p>

            </div>

          </div>


          <Link
            to="/dashboard/integrations"
            className="dm-secondary-btn"
          >
            Manage integrations
            <ArrowUpRight size={17} />
          </Link>

        </section>

      </div>

    </motion.div>

  );

}