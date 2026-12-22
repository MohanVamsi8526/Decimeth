import { useEffect, useMemo, useState } from "react";

import { Link, useNavigate, useParams } from "react-router-dom";

import {
  Activity,
  ArrowLeft,
  Download,
  CircleCheck,
  CircleAlert,
  Clock,
  FileCode,
  FileText,
  GitFork,
  Network,
  ShieldCheck,
  ListChecks,
  FlaskConical,
  LayoutDashboard,
  LoaderCircle
} from "lucide-react";

import { motion } from "framer-motion";

import {
  ReactFlow,
  Background,
  Controls,
  MarkerType
} from "@xyflow/react";

import "@xyflow/react/dist/style.css";

import { apiRequest } from "../services/api";

import { exportReportPdf } from "../services/reportPdf";
import "../styles/report.css";
import "../styles/report-export.css";


const tabs = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "impact", label: "Impact analysis", icon: Activity },
  { id: "graph", label: "Dependency graph", icon: Network },
  { id: "evidence", label: "Evidence verification", icon: ShieldCheck },
  { id: "plan", label: "Implementation plan", icon: ListChecks },
  { id: "diagnostics", label: "Diagnostics", icon: FlaskConical }
];


function list(value) {
  return Array.isArray(value) ? value : [];
}


function pathOf(value) {

  if (typeof value === "string") return value;

  return value?.file || value?.path || "";

}


function humanize(value) {

  return String(value)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

}


function displayValue(value) {

  if (value === null || value === undefined) return "—";

  if (typeof value === "boolean") return value ? "Yes" : "No";

  if (typeof value === "number") {

    return Number.isInteger(value)
      ? value.toLocaleString()
      : Number(value.toFixed(4)).toString();

  }

  return String(value);

}


function StructuredValue({ value }) {

  if (value === null || value === undefined) {

    return <span className="dr-muted">Not available</span>;

  }

  if (Array.isArray(value)) {

    if (!value.length) {

      return <span className="dr-muted">No entries reported.</span>;

    }

    return (

      <div className="dr-structured-list">

        {value.map((item, index) => (

          <div className="dr-structured-item" key={index}>

            <StructuredValue value={item} />

          </div>

        ))}

      </div>

    );

  }

  if (typeof value === "object") {

    return (

      <div className="dr-structured-object">

        {Object.entries(value).map(([key, item]) => (

          <div className="dr-structured-field" key={key}>

            <strong>{humanize(key)}</strong>

            <StructuredValue value={item} />

          </div>

        ))}

      </div>

    );

  }

  return <span>{displayValue(value)}</span>;

}


function Panel({ title, icon: Icon, children }) {

  return (

    <section className="dr-panel">

      <div className="dr-panel-heading">

        {Icon && <Icon size={23} />}

        <h2>{title}</h2>

      </div>

      {children}

    </section>

  );

}


function Metric({ label, value, description }) {

  return (

    <div className="dr-metric">

      <span>{label}</span>

      <strong>{displayValue(value)}</strong>

      {description && <small>{description}</small>}

    </div>

  );

}


function Status({ value }) {

  const normalized = String(value || "unknown")
    .toLowerCase()
    .replace(/\s+/g, "_");

  return (

    <span className={`dr-badge dr-status-${normalized}`}>

      <i />

      {humanize(normalized)}

    </span>

  );

}


function RiskList({ risks }) {

  if (!risks.length) {

    return <p className="dr-muted">No risks were returned by the analysis.</p>;

  }

  return (

    <div className="dr-risk-list">

      {risks.map((risk, index) => (

        <article className="dr-risk" key={index}>

          <div>

            <h3>{risk.risk || risk.title || "Engineering risk"}</h3>

            <Status value={risk.severity} />

          </div>

          <p>
            {risk.mitigation || risk.description || "No mitigation reported."}
          </p>

        </article>

      ))}

    </div>

  );

}


function OverviewTab({ result }) {

  const report = result.report || {};
  const stats = result.repository_statistics || {};
  const scope = result.impact_scope || {};
  const effort = report.effort_estimation || {};

  const direct = list(scope.directly_affected_files);
  const indirect = list(scope.indirectly_affected_files);

  const hours =
    effort.estimated_hours_min != null &&
    effort.estimated_hours_max != null
      ? `${effort.estimated_hours_min}–${effort.estimated_hours_max}h`
      : null;

  return (

    <>

      <div className="dr-metrics-grid">

        <Metric
          label="Repository files"
          value={stats.total_files}
          description="Files in analyzed snapshot"
        />

        <Metric
          label="Direct impact"
          value={direct.length}
          description="Directly affected candidates"
        />

        <Metric
          label="Indirect impact"
          value={indirect.length}
          description="Dependency-related candidates"
        />

        <Metric
          label="Estimated effort"
          value={hours}
          description="AI-generated estimate"
        />

      </div>


      <Panel title="Decision summary" icon={FileText}>

        <p className="dr-summary-text">

          {report.decision_summary || "No decision summary was returned."}

        </p>

        {report.technical_objective && (

          <div className="dr-objective">

            <h3>Technical objective</h3>

            <p>{report.technical_objective}</p>

          </div>

        )}

      </Panel>


      <div className="dr-two-columns">

        <Panel title="Impact summary" icon={Activity}>

          <StructuredValue value={report.impact_summary} />

        </Panel>

        <Panel title="Effort estimation" icon={Clock}>

          <StructuredValue value={report.effort_estimation} />

        </Panel>

      </div>


      <Panel title="Engineering risks" icon={CircleAlert}>

        <RiskList risks={list(report.risks)} />

      </Panel>


      <div className="dr-two-columns">

        <Panel title="Assumptions">

          <StructuredValue value={report.assumptions} />

        </Panel>

        <Panel title="Limitations">

          <StructuredValue value={report.limitations} />

        </Panel>

      </div>

    </>

  );

}


function ImpactTab({ result }) {

  const research = result.research_analysis || {};
  const scope = result.impact_scope || {};
  const report = result.report || {};

  const rankings = list(research.impact_rankings);

  const direct = list(scope.directly_affected_files);
  const indirect = list(scope.indirectly_affected_files);

  const affected = list(report.affected_files);

  const [expanded, setExpanded] = useState(null);

  return (

    <>

      <div className="dr-metrics-grid dr-three-metrics">

        <Metric label="Ranked candidates" value={rankings.length} />

        <Metric label="Direct impact" value={direct.length} />

        <Metric label="Indirect impact" value={indirect.length} />

      </div>


      <Panel title="Ranked affected files" icon={FileCode}>

        <p className="dr-section-description">

          Ranking scores prioritize inspection candidates. They are not
          calibrated probabilities of actual breakage.

        </p>

        {!rankings.length ? (

          <p className="dr-muted">No impact rankings were returned.</p>

        ) : (

          <div className="dr-ranking-list">

            {rankings.map((item, index) => (

              <article
                className="dr-ranking-card"
                key={`${item.file}-${index}`}
              >

                <button
                  className="dr-ranking-row"
                  aria-expanded={expanded === index}
                  onClick={() =>
                    setExpanded(expanded === index ? null : index)
                  }
                >

                  <span className="dr-rank-number">

                    {item.rank || index + 1}

                  </span>

                  <div className="dr-ranked-file">

                    <strong>{item.file}</strong>

                    <small>{humanize(item.classification || "Unspecified")}</small>

                  </div>

                  <div className="dr-score">

                    <small>Impact score</small>

                    <strong>{displayValue(item.impact_score)}</strong>

                  </div>

                  <span>{expanded === index ? "−" : "+"}</span>

                </button>


                {expanded === index && (

                  <div className="dr-ranking-details">

                    <h3>Ranking signals</h3>

                    <StructuredValue value={item.signals} />

                    <h3>Supporting evidence</h3>

                    <StructuredValue value={item.evidence} />

                  </div>

                )}

              </article>

            ))}

          </div>

        )}

      </Panel>


      <div className="dr-two-columns">

        <Panel title="Directly affected files">

          <StructuredValue value={direct} />

        </Panel>

        <Panel title="Indirectly affected files">

          <StructuredValue value={indirect} />

        </Panel>

      </div>


      <Panel title="Recommended file changes" icon={FileText}>

        {affected.length ? (

          affected.map((file, index) => (

            <div className="dr-file-detail" key={index}>

              <h3>{file.file}</h3>

              <StructuredValue value={file} />

            </div>

          ))

        ) : (

          <p className="dr-muted">No file-specific changes were reported.</p>

        )}

      </Panel>

    </>

  );

}


function DependencyGraph({ result }) {

  const scope = result.impact_scope || {};

  const direct = useMemo(
    () => list(scope.directly_affected_files).map(pathOf).filter(Boolean),
    [scope.directly_affected_files]
  );

  const indirect = useMemo(
    () => list(scope.indirectly_affected_files).map(pathOf).filter(Boolean),
    [scope.indirectly_affected_files]
  );

  const relationships = useMemo(

    () => list(scope.dependency_relationships)
      .filter((edge) =>
        typeof edge.source === "string" &&
        typeof edge.target === "string" &&
        edge.source &&
        edge.target
      ),

    [scope.dependency_relationships]

  );

  const [selected, setSelected] = useState(null);


  const graph = useMemo(() => {

    const directSet = new Set(direct);
    const indirectSet = new Set(indirect);

    const all = [...new Set([
      ...direct,
      ...indirect,
      ...relationships.flatMap((edge) => [
        edge.source,
        edge.target
      ])
    ])];

    const visible = all.slice(0, 60);
    const visibleSet = new Set(visible);

    const nodes = visible.map((file, index) => {

      const type = directSet.has(file)
        ? "direct"
        : indirectSet.has(file)
        ? "indirect"
        : "dependency";

      return {

        id: file,

        position: {
          x: (index % 4) * 245,
          y: Math.floor(index / 4) * 125
        },

        data: {
          label: file.split("/").pop()
        },

        className: `dr-graph-node dr-node-${type}`,

        style: {
          width: 205
        },

        draggable: false

      };

    });


    const visibleEdges = relationships.filter((edge) =>

      visibleSet.has(edge.source) &&
      visibleSet.has(edge.target)

    );

    const edges = visibleEdges.slice(0, 120).map((edge, index) => ({

      id: `relationship-${index}`,

      source: edge.source,

      target: edge.target,

      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: "#727985"
      },

      style: {
        stroke: "#727985",
        strokeWidth: 1.5
      },

      type: "smoothstep"

    }));

    return {

      nodes,
      edges,
      totalNodes: all.length

    };

  }, [direct, indirect, relationships]);


  const selectedRelationships = relationships.filter((edge) =>

    edge.source === selected || edge.target === selected

  );


  return (

    <>

      <Panel title="Impact dependency network" icon={Network}>

        <div className="dr-graph-toolbar">

          <div className="dr-graph-legend">

            <span>
              <i className="dr-direct-color" />
              Direct impact
            </span>

            <span>
              <i className="dr-indirect-color" />
              Indirect impact
            </span>

            <span>
              <i className="dr-dependency-color" />
              Other dependency
            </span>

          </div>

          <span className="dr-muted">

            {graph.nodes.length} nodes · {graph.edges.length} edges

          </span>

        </div>


        {graph.nodes.length ? (

          <div className="dr-graph-canvas">

            <ReactFlow
              nodes={graph.nodes}
              edges={graph.edges}
              fitView
              fitViewOptions={{ padding: 0.2, maxZoom: 1 }}
              nodesDraggable={false}
              nodesConnectable={false}
              minZoom={0.15}
              maxZoom={2}
              onNodeClick={(_, node) => setSelected(node.id)}
              colorMode="dark"
            >

              <Background
                color="#30343b"
                gap={22}
                size={1}
              />

              <Controls showInteractive={false} />

            </ReactFlow>

          </div>

        ) : (

          <p className="dr-muted">

            No dependency graph data was returned for this analysis.

          </p>

        )}


        <p className="dr-graph-note">

          Select a node to inspect its file path and relationships.
          Use scroll to zoom and drag the background to navigate.

        </p>

        {(graph.totalNodes > 60 || relationships.length > graph.edges.length) && (

          <p className="dr-graph-note">

            The visualization is limited to 60 nodes and 120 edges for
            readability. The relationship list below retains all returned edges.

          </p>

        )}

      </Panel>


      {selected && (

        <Panel title="Selected component" icon={FileCode}>

          <h3 className="dr-selected-file">{selected}</h3>

          <StructuredValue value={selectedRelationships} />

        </Panel>

      )}


      <Panel title="Dependency relationships">

        <div className="dm-table-container">

          <table className="dm-table">

            <thead>

              <tr>
                <th>Source file</th>
                <th>Relationship</th>
                <th>Target file</th>
              </tr>

            </thead>

            <tbody>

              {relationships.map((edge, index) => (

                <tr key={index}>

                  <td>{edge.source}</td>

                  <td>{humanize(edge.relationship || "Dependency")}</td>

                  <td>{edge.target}</td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

        {!relationships.length && (

          <p className="dr-muted">No dependency edges were reported.</p>

        )}

      </Panel>

    </>

  );

}


function EvidenceTab({ result }) {

  const evidence = result.evidence_verification || {};
  const summary = evidence.summary || {};

  const sourceChecks = list(evidence.source_checks);

  const dependencyChecks = list(evidence.dependency_checks);

  const references = list(evidence.report_reference_checks);

  const [filter, setFilter] = useState("all");


  const filtered = sourceChecks.filter((check) =>

    filter === "all" ||

    String(check.status)
      .toLowerCase()
      .replace(/\s+/g, "_") === filter

  );


  return (

    <>

      <div className="dr-metrics-grid">

        <Metric label="Total checks" value={summary.total_checks} />

        <Metric label="Verified" value={summary.verified} />

        <Metric label="Partially verified" value={summary.partially_verified} />

        <Metric label="Unverified" value={summary.unverified} />

      </div>


      <Panel title="Source evidence verification" icon={ShieldCheck}>

        <div className="dr-evidence-toolbar">

          <p className="dr-section-description">

            Inspect source references and their deterministic verification results.

          </p>

          <select
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
          >

            <option value="all">All checks</option>

            <option value="verified">Verified</option>

            <option value="partially_verified">Partially verified</option>

            <option value="unverified">Unverified</option>

          </select>

        </div>


        {filtered.map((check, index) => (

          <article className="dr-evidence-card" key={index}>

            <div className="dr-evidence-heading">

              <div>

                <h3>{check.file}</h3>

                {check.start_line != null && (

                  <small>
                    Lines {check.start_line}–{check.end_line ?? check.start_line}
                  </small>

                )}

              </div>

              <Status value={check.status} />

            </div>

            <p>{check.reason}</p>

            {check.citation && (

              <div className="dr-citation">
                {displayValue(check.citation)}
              </div>

            )}

            {check.source_hash && (

              <details className="dr-hash">

                <summary>View source hash</summary>

                <code>{check.source_hash}</code>

              </details>

            )}

          </article>

        ))}

        {!filtered.length && (

          <p className="dr-muted">No source checks match this filter.</p>

        )}

      </Panel>


      <Panel title="Dependency verification" icon={Network}>

        {dependencyChecks.map((check, index) => (

          <article className="dr-evidence-card" key={index}>

            <Status value={check.status} />

            <div className="dr-dependency-path">

              {Array.isArray(check.path)
                ? check.path.join(" → ")
                : displayValue(check.path)}

            </div>

            <p>{check.reason}</p>

          </article>

        ))}

        {!dependencyChecks.length && (

          <p className="dr-muted">No dependency checks were reported.</p>

        )}

      </Panel>


      <Panel title="Report reference verification" icon={FileText}>

        {references.map((check, index) => (

          <article className="dr-evidence-card" key={index}>

            <div className="dr-evidence-heading">

              <h3>{check.file || check.section}</h3>

              <Status value={check.status} />

            </div>

            <p>{check.reason}</p>

            <StructuredValue value={check.citations} />

          </article>

        ))}

        {!references.length && (

          <p className="dr-muted">No report reference checks were returned.</p>

        )}

      </Panel>


      <Panel title="Verification limitations">

        <StructuredValue value={evidence.limitations} />

      </Panel>

    </>

  );

}


function ImplementationTab({ result }) {

  const report = result.report || {};

  const steps = list(report.implementation_plan);

  return (

    <>

      <Panel title="Recommended implementation sequence" icon={ListChecks}>

        <div className="dr-timeline">

          {steps.map((step, index) => (

            <article className="dr-timeline-step" key={index}>

              <span className="dr-step-number">
                {step.step_number || index + 1}
              </span>

              <div className="dr-step-body">

                <h3>{step.title || `Step ${index + 1}`}</h3>

                <p>{step.description}</p>

                {list(step.files).map((file, fileIndex) => (

                  <div className="dr-citation" key={fileIndex}>
                    {pathOf(file)}
                  </div>

                ))}

              </div>

            </article>

          ))}

          {!steps.length && (

            <p className="dr-muted">No implementation steps were returned.</p>

          )}

        </div>

      </Panel>


      <Panel title="Testing strategy" icon={ShieldCheck}>

        <StructuredValue value={report.testing_strategy} />

      </Panel>


      <Panel title="Deployment strategy" icon={GitFork}>

        <StructuredValue value={report.deployment_strategy} />

      </Panel>


      <Panel title="Additional recommendations">

        <StructuredValue value={report.recommendations} />

      </Panel>

    </>

  );

}


function DiagnosticsTab({ result }) {

  const research = result.research_analysis || {};
  const performance = result.performance_metrics || {};
  const retrieval = list(research.retrieval_diagnostics);

  return (

    <>

      <div className="dr-metrics-grid dr-three-metrics">

        <Metric
          label="Execution time"
          value={
            performance.total_execution_seconds == null
              ? null
              : `${Number(performance.total_execution_seconds).toFixed(2)}s`
          }
        />

        <Metric
          label="Retrieval mode"
          value={research.retrieval_mode}
        />

        <Metric
          label="Ranked candidates"
          value={research.total_ranked_candidates}
        />

      </div>


      <div className="dr-two-columns">

        <Panel title="Ranking methodology" icon={FlaskConical}>

          <StructuredValue value={research.methodology} />

          <div className="dr-objective">

            <h3>Framework</h3>

            <StructuredValue value={research.framework} />

          </div>

          <div className="dr-objective">

            <h3>Ranking weights</h3>

            <StructuredValue value={research.ranking_weights} />

          </div>

        </Panel>


        <Panel title="Execution stages" icon={Clock}>

          <StructuredValue value={performance.stage_timings} />

        </Panel>

      </div>


      <Panel title="Retrieval diagnostics">

        <div className="dm-table-container">

          <table className="dm-table">

            <thead>

              <tr>
                <th>Retrieved file</th>
                <th>Source lines</th>
                <th>RRF score</th>
                <th>Cache hit</th>
              </tr>

            </thead>

            <tbody>

              {retrieval.map((entry, index) => (

                <tr key={index}>

                  <td>{entry.file}</td>

                  <td>
                    {displayValue(entry.start_line)}–
                    {displayValue(entry.end_line)}
                  </td>

                  <td>{displayValue(entry.rrf_score)}</td>

                  <td>{displayValue(entry.cache_hit)}</td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

        {!retrieval.length && (

          <p className="dr-muted">No retrieval diagnostics were returned.</p>

        )}

      </Panel>


      <Panel title="Score interpretation">

        <StructuredValue value={research.score_interpretation} />

        <div className="dr-objective">

          <h3>Evaluation status</h3>

          <StructuredValue value={research.evaluation_status} />

        </div>

      </Panel>

    </>

  );

}


function ReportWorkspace({ jobId, result, job }) {

  const [activeTab, setActiveTab] = useState("overview");

  const report = result.report || {};


  function renderTab() {

    switch (activeTab) {

      case "impact":
        return <ImpactTab result={result} />;

      case "graph":
        return <DependencyGraph result={result} />;

      case "evidence":
        return <EvidenceTab result={result} />;

      case "plan":
        return <ImplementationTab result={result} />;

      case "diagnostics":
        return <DiagnosticsTab result={result} />;

      default:
        return <OverviewTab result={result} />;

    }

  }


  return (

    <motion.div
      className="dr-workspace"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
    >

      <Link className="dr-back-link" to="/dashboard">

        <ArrowLeft size={19} />

        Back to overview

      </Link>


      <div className="dr-report-header">

        <div>

          <div className="dr-report-status">

            <CircleCheck size={18} />
            Analysis completed

          </div>

          <h1>Engineering Decision Report</h1>

          <p className="dr-report-decision">

            {result.original_decision || job.decision || report.decision_summary}

          </p>

          <div className="dr-repository-name">

            <GitFork size={19} />

            {result.repository || job.repository}

          </div>

        </div>


        
<div className="dr-export-actions">

  <a
    href={`/api/reports/${jobId}/download`}
    className="dm-secondary-btn"
  >
    <Download size={19} />
    Download Markdown
  </a>

  <button
    className="dm-primary-btn"
    onClick={() => {
      try {
        exportReportPdf(result, jobId, job);
      } catch (error) {
        window.alert(error.message || "PDF export failed.");
      }
    }}
  >
    <Download size={20} />
    Export PDF
  </button>

</div>


      </div>


      <nav
        className="dr-tabs"
        aria-label="Report sections"
      >

        {tabs.map(({ id, label, icon: Icon }) => (

          <button
            key={id}
            className={`dr-tab ${activeTab === id ? "dr-tab-active" : ""}`}
            aria-pressed={activeTab === id}
            onClick={() => setActiveTab(id)}
          >

            <Icon size={20} />

            {label}

          </button>

        ))}

      </nav>


      <motion.div
        key={activeTab}
        className="dr-tab-content"
        initial={{ opacity: 0, y: 7 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.23 }}
      >

        {renderTab()}

      </motion.div>

    </motion.div>

  );

}


export default function EngineeringReport() {

  const { jobId } = useParams();

  const navigate = useNavigate();

  const [job, setJob] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);


  useEffect(() => {

    let cancelled = false;
    let timer;

    setJob(null);
    setResult(null);
    setError("");


    async function poll() {

      try {

        const response = await apiRequest(`/api/status/${jobId}`);

        if (cancelled) return;

        setJob(response);

        if (response.status === "completed") {

          let completedResult = response.result;

          if (!completedResult?.report) {

            const reportResponse = await apiRequest(
              `/api/reports/${jobId}`
            );

            completedResult =
              reportResponse.result || reportResponse;

          }

          if (!completedResult?.report) {

            throw new Error("Analysis completed, but report data is unavailable.");

          }

          if (!cancelled) {

            setResult(completedResult);

          }

        } else if (["queued", "processing"].includes(response.status)) {

          timer = setTimeout(poll, 5000);

        }

      } catch (err) {

        if (cancelled) return;

        if (err.status === 401) {

          navigate("/login", { replace: true });

          return;

        }

        setError(err.message || "Unable to retrieve the engineering report.");

      }

    }


    poll();


    return () => {

      cancelled = true;

      clearTimeout(timer);

    };

  }, [jobId, retry, navigate]);


  if (error) {

    return (

      <div className="dm-panel dm-empty-state">

        <CircleAlert size={42} />

        <h3>{error}</h3>

        <button
          className="dm-secondary-btn"
          onClick={() => setRetry((value) => value + 1)}
        >
          Retry
        </button>

      </div>

    );

  }


  if (!job) {

    return (

      <div className="dm-loading-inline">

        <LoaderCircle className="dm-spin" />

        Retrieving analysis...

      </div>

    );

  }


  if (result) {

    return (

      <ReportWorkspace
        key={jobId}
        jobId={jobId}
        result={result}
        job={job}
      />

    );

  }


  const failed = job.status === "failed";

  return (

    <div className="dm-panel dm-analysis-status">

      <div
        className={`dm-analysis-status-icon ${
          failed ? "" : "dm-processing-pulse"
        }`}
      >

        {failed
          ? <CircleAlert size={45} />
          : <Activity size={45} />}

      </div>

      <h2>

        {failed
          ? "Analysis failed"
          : job.status === "queued"
          ? "Analysis queued"
          : job.status === "completed"
          ? "Preparing your report"
          : "Analyzing your engineering decision"}

      </h2>

      <p>{job.decision}</p>

      {failed ? (

        <div className="dm-error">

          {job.error || "The analysis could not complete."}

        </div>

      ) : (

        <div className="dm-live-status">

          <LoaderCircle size={20} className="dm-spin" />

          {job.status}

        </div>

      )}

      <Link to="/dashboard" className="dm-secondary-btn">

        Return to overview

      </Link>

    </div>

  );

}
