import { useEffect, useState } from "react";

import {
  FlaskConical,
  RefreshCw,
  CircleCheck,
  CircleAlert,
  LoaderCircle
} from "lucide-react";

import { motion } from "framer-motion";

import { apiRequest } from "../services/api";


function format(value) {

  if (value === null || value === undefined) return "—";

  const number = Number(value);

  return Number.isFinite(number)
    ? number.toFixed(4)
    : "—";

}


function humanize(value) {

  return String(value || "")
    .replace(/_/g, " ");

}


function Metric({ title, value }) {

  return (
    <div className="dr-metric">
      <span>{title}</span>
      <strong>{value ?? "—"}</strong>
    </div>
  );

}


function EvaluationTable({ rows, k }) {

  const metrics = [

    ["precision_at_k", `Precision@${k}`],

    ["recall_at_k", `Recall@${k}`],

    ["f1_at_k", `F1@${k}`],

    ["rr_at_k", `MRR@${k}`],

    ["ap_at_k", `MAP@${k}`],

    ["ndcg_at_k", `nDCG@${k}`]

  ];


  return (

    <div className="dm-table-container">

      <table className="dm-table">

        <thead>

          <tr>

            <th>Method</th>

            <th>Cases</th>

            {metrics.map(([key, title]) => (

              <th key={key}>{title}</th>

            ))}

          </tr>

        </thead>


        <tbody>

          {rows.map((row) => (

            <tr key={row.method}>

              <td>{humanize(row.method)}</td>

              <td>{row.evaluated_cases}</td>

              {metrics.map(([key]) => (

                <td key={key}>
                  {format(row[key])}
                </td>

              ))}

            </tr>

          ))}

        </tbody>

      </table>

    </div>

  );

}


function ComparisonChart({ rows, metric, title }) {

  return (

    <div className="mg-metric-chart">

      <h3>{title}</h3>


      {rows.map((row) => {

        const score = Number(row[metric]);

        if (

          row[metric] == null ||

          !Number.isFinite(score) ||

          score < 0 ||

          score > 1

        ) return null;


        return (

          <div className="mg-bar-row" key={row.method}>

            <div className="mg-bar-label">

              <span>{humanize(row.method)}</span>

              <strong>{format(score)}</strong>

            </div>


            <div className="mg-bar-track">

              <motion.div

                className="mg-bar-fill"

                initial={{ width: 0 }}

                animate={{ width: `${score * 100}%` }}

                transition={{ duration: 0.7 }}

              />

            </div>

          </div>

        );

      })}

    </div>

  );

}


export default function ControlledResearch() {

  const [data, setData] = useState(null);

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");

  const [refresh, setRefresh] = useState(0);


  useEffect(() => {

    let cancelled = false;


    async function load() {

      setLoading(true);

      setError("");


      try {

        const response = await apiRequest(

          "/api/research/controlled"

        );


        if (!cancelled) {

          setData(response);

        }

      } catch (err) {

        if (!cancelled) {

          setError(

            err.message ||

            "Unable to load controlled research results."

          );

        }

      } finally {

        if (!cancelled) {

          setLoading(false);

        }

      }

    }


    load();


    return () => {

      cancelled = true;

    };

  }, [refresh]);


  return (

    <div className="mg-research-stack">


      <section className="mg-research-hero">

        <div className="dm-module-icon">

          <FlaskConical size={28} />

        </div>

        <h2>Controlled research evaluation</h2>

        <p>

          Historical snapshot evaluation using shared retrieval inputs,

          consistent ranking configurations and measurable

          engineering impact predictions.

        </p>


        <div className="mg-research-stage">

          <button

            className="dm-secondary-btn"

            onClick={() => setRefresh((value) => value + 1)}

          >

            <RefreshCw size={18} />

            Refresh experiment results

          </button>

          {data?.run_id && (

            <span>Run: {data.run_id}</span>

          )}

        </div>

      </section>


      {error && (

        <div className="dm-error">

          <CircleAlert size={20} />

          {error}

        </div>

      )}


      {loading ? (

        <div className="dm-loading-inline">

          <LoaderCircle className="dm-spin" />

          Loading controlled results...

        </div>

      ) : !error && data?.status !== "available" ? (

        <div className="dm-panel">

          <p>{data?.message || "No evaluation results available."}</p>

        </div>

      ) : !error && (

        <>


          <div className="dr-metrics-grid">

            <Metric

              title="Evaluated cases"

              value={data.evaluated_cases}

            />

            <Metric

              title="Repositories"

              value={data.repository_count}

            />

            <Metric

              title="Failed cases"

              value={data.failed_cases}

            />

            <Metric

              title="Ranking cutoff"

              value={`K = ${data.k}`}

            />

          </div>


          <section className="dr-panel">

            <div className="dr-panel-heading">

              {data.heir_consistent

                ? <CircleCheck size={23} />

                : <CircleAlert size={23} />}

              <h2>HEIR consistency verification</h2>

            </div>


            <p>

              {data.heir_consistent

                ? `Benchmark HEIR and ablation Full HEIR produced identical ranked predictions across ${data.consistency_cases} matching cases.`

                : "Matching HEIR rankings could not be confirmed."}

            </p>

          </section>


          <section className="dr-panel">

            <div className="dr-panel-heading">

              <h2>Controlled benchmark performance</h2>

            </div>


            <EvaluationTable

              rows={data.benchmark || []}

              k={data.k}

            />


            <ComparisonChart

              rows={data.benchmark || []}

              metric="f1_at_k"

              title={`F1@${data.k} comparison`}

            />


            <ComparisonChart

              rows={data.benchmark || []}

              metric="ndcg_at_k"

              title={`nDCG@${data.k} comparison`}

            />

          </section>


          <section className="dr-panel">

            <div className="dr-panel-heading">

              <h2>Controlled ablation study</h2>

            </div>


            <EvaluationTable

              rows={data.ablation || []}

              k={data.k}

            />


            <ComparisonChart

              rows={data.ablation || []}

              metric="ndcg_at_k"

              title="Component-level ranking performance"

            />

          </section>


          <section className="dr-panel">

            <div className="dr-panel-heading">

              <h2>Individual evaluation cases</h2>

            </div>


            <div className="dm-table-container">

              <table className="dm-table">

                <thead>

                  <tr>

                    <th>Repository</th>

                    <th>Engineering decision</th>

                    <th>BM25 F1</th>

                    <th>Hybrid F1</th>

                    <th>HEIR F1</th>

                  </tr>

                </thead>


                <tbody>

                  {(data.cases || []).map((item) => (

                    <tr key={item.case_id}>

                      <td>

                        {String(item.repository || "")

                          .split("/")

                          .slice(-2)

                          .join("/")}

                      </td>

                      <td>{item.decision}</td>

                      <td>{format(item.metrics?.BM25?.f1)}</td>

                      <td>{format(item.metrics?.Hybrid?.f1)}</td>

                      <td>{format(item.metrics?.HEIR?.f1)}</td>

                    </tr>

                  ))}

                </tbody>

              </table>

            </div>

          </section>


          <section className="dr-panel">

            <div className="dr-panel-heading">

              <h2>Experimental limitations</h2>

            </div>


            {(data.limitations || []).map((item, index) => (

              <div

                className="mg-data-item"

                key={index}

                style={{ marginBottom: 10 }}

              >

                {item}

              </div>

            ))}


            <p className="mg-muted">

              These are exploratory results. Performance on the

              evaluated cases does not establish general superiority

              or statistical significance.

            </p>

          </section>


        </>

      )}


    </div>

  );

}