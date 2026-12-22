import { useState } from "react";
import { motion } from "framer-motion";
import {
  GitFork,
  ShieldCheck,
  FlaskConical,
  Download,
  LoaderCircle,
  CircleAlert
} from "lucide-react";

import { apiRequest } from "../services/api";


function unique(values) {
  return [...new Set(values.filter(Boolean))];
}


function filePath(value) {
  return typeof value === "string"
    ? value
    : value?.file || value?.path || "";
}


function normalizePath(value) {
  return String(value || "")
    .trim()
    .replace(/\\/g, "/")
    .replace(/^\.\//, "");
}


function getSnapshot(response, result) {

  const candidates = unique([
    response.commit_sha,
    result.commit_sha,
    result.repository_statistics?.commit_sha,
    ...(result.research_analysis?.retrieval_diagnostics || [])
      .map((entry) => entry.commit_sha)
  ].map((value) => String(value || "").toLowerCase()));

  return candidates.length === 1
    ? candidates[0]
    : null;

}


function getReportStats(report) {

  const result = report.result;

  const scope = result.impact_scope || {};

  const evidence = result.evidence_verification?.summary || {};

  const effort = result.report?.effort_estimation || {};

  const risks = result.report?.risks;

  const direct = unique(
    (scope.directly_affected_files || []).map(filePath)
  );

  const indirect = unique(
    (scope.indirectly_affected_files || []).map(filePath)
  );

  const ranking = unique(
    (result.research_analysis?.impact_rankings || [])
      .map(filePath)
      .map(normalizePath)
  );

  return {

    direct,
    indirect,
    ranking,

    affected: unique([...direct, ...indirect]),

    verified: evidence.verified,

    partial: evidence.partially_verified,

    unverified: evidence.unverified,

    totalChecks: evidence.total_checks,

    highRisks: Array.isArray(risks)
      ? risks.filter((risk) =>
          ["high", "critical"].includes(
            String(risk.severity).toLowerCase()
          )
        ).length
      : null,

    effort:
      effort.estimated_hours_min != null &&
      effort.estimated_hours_max != null

        ? `${effort.estimated_hours_min}–${effort.estimated_hours_max} hours`

        : "Not available"

  };

}


function ReportPicker({ title, report, onLoad }) {

  const [id, setId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");


  async function loadReport(event) {

    event.preventDefault();

    setLoading(true);
    setError("");

    onLoad(null);

    try {

      const value = id.trim()
        .replace(/\/$/, "")
        .split("/")
        .pop();

      if (!value) {

        throw new Error("Enter a completed analysis ID.");

      }

      const response = await apiRequest(
        `/api/reports/${encodeURIComponent(value)}`
      );

      const result = response.result || response;

      if (!result?.report) {

        throw new Error("This analysis does not contain a completed report.");

      }

      onLoad({

        id: value,

        repository: result.repository || response.repository,

        commit: getSnapshot(response, result),

        decision: result.original_decision || response.decision,

        result

      });

    } catch (err) {

      setError(err.message);

    } finally {

      setLoading(false);

    }

  }


  return (

    <form className="dm-panel" onSubmit={loadReport}>

      <h2>{title}</h2>

      <p className="mg-muted">
        Paste an analysis ID or its dashboard report URL.
      </p>

      <div className="dm-form-input" style={{ margin: "20px 0" }}>
        <input
          value={id}
          onChange={(event) => setId(event.target.value)}
          placeholder="Analysis ID or URL"
          required
        />
      </div>

      <button
        className="dm-primary-btn"
        disabled={loading}
        type="submit"
      >
        {loading && <LoaderCircle size={18} className="dm-spin" />}

        {loading ? "Loading..." : "Load report"}
      </button>

      {error && (
        <div className="dm-error" style={{ marginTop: 18 }}>
          {error}
        </div>
      )}

      {report && (

        <div className="dr-objective">

          <h3>{report.repository}</h3>

          <p>{report.decision}</p>

          <p className="mg-muted" style={{ marginTop: 10 }}>

            Snapshot: {report.commit || "Not verified"}

          </p>

        </div>

      )}

    </form>

  );

}


function calculateMetrics(predicted, truth, k) {

  const ranked = unique(predicted).slice(0, k);

  const actual = new Set(truth);

  let hits = 0;
  let reciprocalRank = 0;
  let averagePrecision = 0;
  let dcg = 0;

  ranked.forEach((file, index) => {

    if (actual.has(file)) {

      hits += 1;

      if (!reciprocalRank) {

        reciprocalRank = 1 / (index + 1);

      }

      averagePrecision += hits / (index + 1);

      dcg += 1 / Math.log2(index + 2);

    }

  });


  const precision = hits / k;

  const recall = actual.size ? hits / actual.size : 0;

  const f1 = precision + recall

    ? 2 * precision * recall / (precision + recall)

    : 0;

  const idealCount = Math.min(k, actual.size);

  let idealDcg = 0;

  for (let i = 0; i < idealCount; i++) {

    idealDcg += 1 / Math.log2(i + 2);

  }


  return {

    precision_at_k: precision,

    recall_at_k: recall,

    f1_at_k: f1,

    reciprocal_rank_at_k: reciprocalRank,

    average_precision_at_k:
      idealCount ? averagePrecision / idealCount : 0,

    ndcg_at_k: idealDcg ? dcg / idealDcg : 0,

    matched_files: ranked.filter((file) => actual.has(file)),

    missed_files: [...actual].filter(
      (file) => !ranked.includes(file)
    ),

    predicted_count: ranked.length,

    ground_truth_count: actual.size

  };

}


function exportEvaluation(cases) {

  const metrics = [
    "precision_at_k",
    "recall_at_k",
    "f1_at_k",
    "reciprocal_rank_at_k",
    "average_precision_at_k",
    "ndcg_at_k"
  ];

  const summary = {};

  for (const k of unique(cases.map((item) => item.k))) {

    const group = cases.filter((item) => item.k === k);

    summary[k] = {

      evaluated_cases: group.length,

      average_metrics: Object.fromEntries(

        metrics.map((metric) => [

          metric,

          group.reduce(
            (sum, item) => sum + item.metrics[metric],
            0
          ) / group.length

        ])

      )

    };

  }

  const output = {

    framework: "Decimeth Decision Lab",

    generated_at: new Date().toISOString(),

    label_source: "User-supplied historical Git changed files",

    limitations: [
      "Commit relationships and labels are user-attested.",
      "Changed files are an imperfect proxy for engineering impact.",
      "Cases are stored in the current browser session until exported.",
      "No independent verification of experimental leakage is performed."
    ],

    summary,

    cases

  };

  const blob = new Blob(
    [JSON.stringify(output, null, 2)],
    { type: "application/json" }
  );

  const url = URL.createObjectURL(blob);

  const anchor = document.createElement("a");

  anchor.href = url;

  anchor.download = "decimeth-historical-evaluation.json";

  anchor.click();

  setTimeout(() => URL.revokeObjectURL(url), 1000);

}


export default function DecisionLab() {

  const [reportA, setReportA] = useState(null);
  const [reportB, setReportB] = useState(null);

  const [parent, setParent] = useState("");
  const [target, setTarget] = useState("");
  const [changedFiles, setChangedFiles] = useState("");

  const [attested, setAttested] = useState(false);
  const [k, setK] = useState(10);

  const [cases, setCases] = useState([]);
  const [error, setError] = useState("");


  const statsA = reportA ? getReportStats(reportA) : null;

  const statsB = reportB ? getReportStats(reportB) : null;


  const sameRepository = reportA && reportB &&

    Boolean(reportA.repository) &&

    String(reportA.repository).replace(/\/$/, "").toLowerCase() ===

    String(reportB.repository).replace(/\/$/, "").toLowerCase();


  const comparable = sameRepository &&

    Boolean(reportA.commit) &&

    reportA.commit === reportB.commit;


  const comparisonRows = comparable ? [

    ["Direct impact", statsA.direct.length, statsB.direct.length],

    ["Indirect impact", statsA.indirect.length, statsB.indirect.length],

    ["Total affected candidates", statsA.affected.length, statsB.affected.length],

    ["Ranked candidate count", statsA.ranking.length, statsB.ranking.length],

    ["High or critical risks", statsA.highRisks, statsB.highRisks],

    ["Estimated effort", statsA.effort, statsB.effort],

    ["Verified checks", statsA.verified, statsB.verified],

    ["Unverified checks", statsA.unverified, statsB.unverified]

  ] : [];


  function validateHistory() {

    setError("");

    if (!reportA?.commit || !statsA?.ranking.length) {

      setError("Load Report A with a verified snapshot and impact ranking.");

      return;

    }

    const base = parent.trim().toLowerCase();

    const child = target.trim().toLowerCase();

    if (
      !/^[a-f0-9]{40}$/.test(base) ||
      !/^[a-f0-9]{40}$/.test(child) ||
      base === child ||
      base !== reportA.commit
    ) {

      setError(
        "Provide distinct full commit SHAs. The parent must match Report A's snapshot."
      );

      return;

    }

    if (!attested) {

      setError("Confirm the historical validation conditions.");

      return;

    }

    const truth = unique(
      changedFiles.split(/\r?\n/).map(normalizePath)
    );

    if (!truth.length) {

      setError("Enter the actual changed files, one per line.");

      return;

    }

    const record = {

      report_id: reportA.id,

      repository: reportA.repository,

      parent_commit: base,

      target_commit: child,

      decision: reportA.decision,

      k,

      ground_truth_files: truth,

      predicted_files: statsA.ranking.slice(0, k),

      metrics: calculateMetrics(statsA.ranking, truth, k)

    };

    setCases((previous) => [

      ...previous.filter((item) =>

        !(
          item.report_id === record.report_id &&
          item.target_commit === record.target_commit &&
          item.k === record.k
        )

      ),

      record

    ]);

  }


  const latest = cases[cases.length - 1];


  return (

    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="mg-research-stack"
    >

      <div className="dm-page-heading">

        <div>
          <h1>Decision Lab</h1>

          <p>
            Compare alternatives, inspect evidence and validate
            engineering impact predictions.
          </p>
        </div>

      </div>


      <section className="mg-research-hero">

        <div className="dm-module-icon">
          <FlaskConical size={28} />
        </div>

        <h2>Decision comparison and validation</h2>

        <p>
          Investigate competing engineering approaches using
          completed Decimeth analyses and historical change labels.
        </p>

      </section>


      <div className="mg-research-two">

        <ReportPicker
          title="Alternative A"
          report={reportA}
          onLoad={setReportA}
        />

        <ReportPicker
          title="Alternative B"
          report={reportB}
          onLoad={setReportB}
        />

      </div>


      <section className="dr-panel">

        <div className="dr-panel-heading">
          <GitFork size={24} />
          <h2>Engineering decision comparison</h2>
        </div>

        {!reportA || !reportB ? (

          <p>Load two completed engineering decision reports.</p>

        ) : !comparable ? (

          <div className="dm-error">

            <CircleAlert size={22} />

            The reports do not have a confirmed matching repository
            snapshot. A controlled comparison is unavailable.

          </div>

        ) : (

          <>

            <div className="dm-table-container">

              <table className="dm-table">

                <thead>
                  <tr>
                    <th>Comparison criterion</th>
                    <th>Alternative A</th>
                    <th>Alternative B</th>
                  </tr>
                </thead>

                <tbody>

                  {comparisonRows.map(([label, a, b]) => (

                    <tr key={label}>
                      <td>{label}</td>
                      <td>{a ?? "Not available"}</td>
                      <td>{b ?? "Not available"}</td>
                    </tr>

                  ))}

                </tbody>

              </table>

            </div>


            <div className="dr-objective">

              <h3>Shared affected files</h3>

              {statsA.affected.filter((file) =>
                statsB.affected.includes(file)
              ).map((file) => (

                <div className="dr-citation" key={file}>
                  {file}
                </div>

              ))}

              <p className="mg-muted">

                Fewer affected files or lower estimated effort do
                not automatically make an alternative preferable.

              </p>

            </div>

          </>

        )}

      </section>


      <section className="dr-panel">

        <div className="dr-panel-heading">

          <ShieldCheck size={24} />

          <h2>Evidence reliability assessment</h2>

        </div>


        {!statsA ? (

          <p>Load Alternative A to evaluate its evidence.</p>

        ) : (

          <>

            <div className="dr-metrics-grid">

              {[
                ["Total checks", statsA.totalChecks],
                ["Verified", statsA.verified],
                ["Partially verified", statsA.partial],
                ["Unverified", statsA.unverified]
              ].map(([label, value]) => (

                <div className="dr-metric" key={label}>
                  <span>{label}</span>
                  <strong>{value ?? "—"}</strong>
                </div>

              ))}

            </div>

            <div className="dr-objective">

              <h3>Review recommendation</h3>

              <p>

                {statsA.totalChecks == null ||
                 statsA.totalChecks === 0

                  ? "Insufficient verification data. Do not rely on unsupported conclusions."

                  : (statsA.partial || 0) + (statsA.unverified || 0) > 0

                  ? "Some evidence is incomplete or unverified. Inspect those claims manually before implementation."

                  : "Reported checks are available. Verify the engineering conclusions independently before implementation."}

              </p>

              <p className="mg-muted">
                Verification status is not a calibrated probability
                of engineering correctness.
              </p>

            </div>

          </>

        )}

      </section>


      <section className="dm-panel dm-analysis-form">

        <h2>Historical commit validation</h2>

        <p className="dm-form-description">

          Compare Alternative A's ranked file predictions with
          observed changes in a subsequent historical commit.

        </p>


        <label>Parent commit SHA</label>

        <div className="dm-form-input">

          <input
            value={parent}
            onChange={(event) => setParent(event.target.value)}
            placeholder="Full SHA of the analyzed repository snapshot"
          />

        </div>


        <label>Target commit SHA</label>

        <div className="dm-form-input">

          <input
            value={target}
            onChange={(event) => setTarget(event.target.value)}
            placeholder="Full SHA of the subsequent Git commit"
          />

        </div>


        <label>Actual changed files</label>

        <textarea
          rows={7}
          value={changedFiles}
          onChange={(event) => setChangedFiles(event.target.value)}
          placeholder={"src/server.js\nsrc/routes/auth.js\nsrc/services/cache.js"}
        />


        <label>Ranking cutoff</label>

        <select
          className="mg-select"
          value={k}
          onChange={(event) => setK(Number(event.target.value))}
        >
          <option value={5}>Top 5 files</option>
          <option value={10}>Top 10 files</option>
          <option value={20}>Top 20 files</option>
        </select>


        <label style={{
          display: "flex",
          alignItems: "flex-start",
          gap: 12,
          lineHeight: 1.8
        }}>

          <input
            type="checkbox"
            checked={attested}
            onChange={(event) => setAttested(event.target.checked)}
          />

          I verified that the target commit follows the analyzed
          parent, that the supplied labels are accurate, and that
          the decision did not reveal future changed files.

        </label>


        {error && (

          <div className="dm-error">
            <CircleAlert size={20} />
            {error}
          </div>

        )}


        <button
          className="dm-primary-btn"
          type="button"
          onClick={validateHistory}
        >
          Run historical validation
        </button>


        <p className="mg-muted" style={{ marginTop: 16 }}>

          This is a user-attested evaluation. Decimeth does not
          independently verify the supplied commit relationship
          or ground-truth file labels.

        </p>

      </section>


      {latest && (

        <section className="dr-panel">

          <div className="dr-panel-heading">
            <FlaskConical size={24} />
            <h2>Historical evaluation results (K = {latest.k})</h2>
          </div>

          <div className="dr-metrics-grid dr-three-metrics">

            {[
              ["Precision@K", "precision_at_k"],
              ["Recall@K", "recall_at_k"],
              ["F1@K", "f1_at_k"],
              ["RR@K", "reciprocal_rank_at_k"],
              ["AP@K", "average_precision_at_k"],
              ["nDCG@K", "ndcg_at_k"]
            ].map(([label, key]) => (

              <div className="dr-metric" key={key}>

                <span>{label}</span>

                <strong>
                  {latest.metrics[key].toFixed(3)}
                </strong>

              </div>

            ))}

          </div>


          <div className="dr-objective">

            <h3>Correctly predicted files</h3>

            {latest.metrics.matched_files.length ? (

              latest.metrics.matched_files.map((file) => (

                <div className="dr-citation" key={file}>
                  {file}
                </div>

              ))

            ) : <p>No matching files at this cutoff.</p>}

          </div>


          <div className="dr-objective">

            <h3>Missed files</h3>

            {latest.metrics.missed_files.map((file) => (

              <div className="dr-citation" key={file}>
                {file}
              </div>

            ))}

          </div>


          <div className="dr-objective">

            <p>Evaluation cases in this session: {cases.length}</p>

            <button
              className="dm-primary-btn"
              style={{ marginTop: 16 }}
              onClick={() => exportEvaluation(cases)}
            >
              <Download size={19} />
              Export evaluation dataset
            </button>

          </div>

        </section>

      )}

      <p className="mg-muted">

        Precision@K uses K as its denominator. AP@K uses
        the smaller of K and the number of reference files.
        Aggregate results are grouped by K in the exported dataset.

      </p>

    </motion.div>

  );

}