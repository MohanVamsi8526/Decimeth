import { useEffect, useState } from "react";

import {
  Link,
  useNavigate,
  useSearchParams
} from "react-router-dom";

import {
  GitFork,
  ArrowUpRight,
  ArrowRight,
  Search,
  Folder,
  Star,
  ChevronLeft,
  ChevronRight,
  LoaderCircle,
  CircleCheck,
  CircleAlert,
  Network,
  ShieldCheck,
  FileText
} from "lucide-react";

import { motion } from "framer-motion";

import { apiRequest } from "../services/api";

export { default as AnalysisStatusPage } from "./EngineeringReport";


export function RepositoriesPage({ user }) {

  const [repositories, setRepositories] = useState([]);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [hasNextPage, setHasNextPage] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const navigate = useNavigate();


  useEffect(() => {

    if (!user.github_connected) return;

    let cancelled = false;

    async function loadRepositories() {

      setLoading(true);
      setError("");

      try {

        const response = await apiRequest(
          `/api/repositories?page=${page}`
        );

        if (cancelled) return;

        setRepositories(response.repositories || []);
        setHasNextPage(Boolean(response.has_next_page));

      } catch (err) {

        if (cancelled) return;

        if (err.status === 401) {
          navigate("/login", { replace: true });
          return;
        }

        setError(err.message || "Unable to load repositories.");

      } finally {

        if (!cancelled) setLoading(false);

      }

    }

    loadRepositories();

    return () => {
      cancelled = true;
    };

  }, [page, user.github_connected, navigate]);


  const filtered = repositories.filter((repo) =>

    `${repo.name || ""} ${repo.description || ""} ${repo.language || ""}`
      .toLowerCase()
      .includes(search.toLowerCase())

  );


  return (

    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
    >

      <div className="dm-page-heading">

        <div>
          <h1>Repositories</h1>
          <p>Explore and analyze your engineering repositories.</p>
        </div>

        <Link to="/dashboard/new" className="dm-primary-btn">
          Analyze repository
          <ArrowUpRight size={20} />
        </Link>

      </div>


      <div className="dm-module-banner">

        <div className="dm-module-icon">
          <GitFork size={30} />
        </div>

        <div>

          <h2>GitHub integration</h2>

          <p>

            {user.github_connected
              ? `Connected as ${user.github_username || "GitHub user"}`
              : "Sign in with GitHub to browse your repositories."}

          </p>

        </div>

        {!user.github_connected ? (

          <a
            href="/api/auth/github/login"
            className="dm-primary-btn"
          >
            Sign in with GitHub
            <ArrowUpRight size={19} />
          </a>

        ) : (

          <span className="dm-connected-label">
            <CircleCheck size={18} />
            Connected
          </span>

        )}

      </div>


      {!user.github_connected ? (

        <section className="dm-panel dm-empty-state">

          <Folder size={42} />

          <h3>Analyze without connecting GitHub</h3>

          <p>
            You can submit the URL of a public GitHub repository directly.
          </p>

          <Link to="/dashboard/new" className="dm-primary-btn">
            Enter repository URL
            <ArrowRight size={19} />
          </Link>

        </section>

      ) : (

        <>

          <div className="dm-repository-toolbar">

            <h2>Your repositories</h2>

            <div className="dm-search-field">

              <Search size={20} />

              <input
                placeholder="Search this page..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />

            </div>

          </div>


          {error && (

            <div className="dm-error">
              <CircleAlert size={20} />
              {error}
            </div>

          )}


          {loading ? (

            <div className="dm-loading-inline">
              <LoaderCircle className="dm-spin" />
              Loading repositories...
            </div>

          ) : !error && (

            <div className="dm-repository-grid">

              {filtered.map((repo, index) => (

                <motion.article
                  className="dm-repository-card"
                  key={repo.id || repo.full_name}
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: Math.min(index * 0.035, 0.4) }}
                  whileHover={{ y: -4 }}
                >

                  <div className="dm-repository-card-top">

                    <div className="dm-module-icon">
                      <Folder size={23} />
                    </div>

                    <span className="dm-repo-visibility">
                      {repo.private ? "Private" : "Public"}
                    </span>

                  </div>

                  <h3>{repo.name}</h3>

                  <p>

                    {repo.description || "No repository description available."}

                  </p>

                  <div className="dm-repo-meta">

                    <span>{repo.language || "Not specified"}</span>

                    <span>
                      <Star size={16} />
                      {repo.stars || 0}
                    </span>

                    <span>
                      <GitFork size={16} />
                      {repo.forks || 0}
                    </span>

                  </div>


                  <div className="dm-repo-footer">

                    {!repo.private ? (

                      <Link
                        className="dm-primary-btn"
                        to={`/dashboard/new?repository=${encodeURIComponent(
                          repo.url || `https://github.com/${repo.full_name}`
                        )}`}
                      >
                        Analyze
                        <ArrowUpRight size={17} />
                      </Link>

                    ) : (

                      <small>Private repository analysis not enabled</small>

                    )}

                    {repo.url && (

                      <a
                        href={repo.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="dm-secondary-btn"
                      >
                        View
                      </a>

                    )}

                  </div>

                </motion.article>

              ))}

            </div>

          )}


          {!loading && !error && filtered.length === 0 && (

            <div className="dm-panel dm-empty-state">

              <Folder size={35} />

              <h3>No matching repositories</h3>

            </div>

          )}


          <div className="dm-pagination">

            <button
              className="dm-secondary-btn"
              disabled={page === 1 || loading}
              onClick={() => setPage((value) => value - 1)}
            >
              <ChevronLeft size={18} />
              Previous
            </button>

            <span>Page {page}</span>

            <button
              className="dm-secondary-btn"
              disabled={!hasNextPage || loading}
              onClick={() => setPage((value) => value + 1)}
            >
              Next
              <ChevronRight size={18} />
            </button>

          </div>

        </>

      )}

    </motion.div>

  );

}


function validRepository(value) {

  try {

    const url = new URL(value);

    return (

      url.protocol === "https:" &&
      url.hostname === "github.com" &&
      url.pathname.split("/").filter(Boolean).length === 2 &&
      !url.username &&
      !url.password &&
      !url.port &&
      !url.search &&
      !url.hash

    );

  } catch {

    return false;

  }

}


async function submitAnalysis(repository, decision) {

  const csrfCookie = document.cookie
    .split("; ")
    .find((item) => item.startsWith("csrf_access_token="));

  const csrfToken = csrfCookie

    ? decodeURIComponent(
        csrfCookie.substring("csrf_access_token=".length)
      )

    : "";

  const response = await fetch("/api/analyze", {

    method: "POST",

    credentials: "include",

    headers: {
      "Content-Type": "application/json",
      "X-CSRF-TOKEN": csrfToken
    },

    body: JSON.stringify({
      repository,
      decision
    })

  });

  const data = await response.json();

  if (!response.ok) {

    const error = new Error(

      data.error ||
      data.message ||
      data.msg ||
      "Analysis submission failed."

    );

    error.status = response.status;

    throw error;

  }

  return data;

}


export function NewAnalysisPage() {

  const [params] = useSearchParams();

  const [repository, setRepository] = useState(
    params.get("repository") || ""
  );

  const [decision, setDecision] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const navigate = useNavigate();


  async function handleSubmit(event) {

    event.preventDefault();

    if (submitting) return;

    setError("");

    if (!validRepository(repository.trim())) {

      setError("Enter a valid GitHub repository URL.");
      return;

    }

    if (!decision.trim()) {

      setError("Describe the engineering decision you want to analyze.");
      return;

    }

    setSubmitting(true);

    try {

      const response = await submitAnalysis(
        repository.trim(),
        decision.trim()
      );

      if (!response.job_id) {

        throw new Error("The backend did not return an analysis ID.");

      }

      navigate(`/dashboard/analysis/${response.job_id}`);

    } catch (err) {

      if (err.status === 401) {

        navigate("/login", { replace: true });
        return;

      }

      setError(err.message);

    } finally {

      setSubmitting(false);

    }

  }


  const capabilities = [

    {
      icon: Search,
      title: "Repository retrieval",
      description: "Hybrid semantic and keyword-based code retrieval."
    },

    {
      icon: Network,
      title: "Impact analysis",
      description: "Identify direct and indirect dependency impact."
    },

    {
      icon: ShieldCheck,
      title: "Evidence verification",
      description: "Validate source references and dependency paths."
    },

    {
      icon: FileText,
      title: "Engineering report",
      description: "Generate implementation steps, risks and testing guidance."
    }

  ];


  return (

    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
    >

      <div className="dm-page-heading">

        <div>

          <h1>New engineering analysis</h1>

          <p>Understand a proposed change before implementing it.</p>

        </div>

      </div>


      <div className="dm-analysis-layout">

        <form
          className="dm-panel dm-analysis-form"
          onSubmit={handleSubmit}
        >

          <h2>Describe your decision</h2>

          <p className="dm-form-description">

            Provide a public GitHub repository and a specific engineering
            decision to investigate.

          </p>


          <label htmlFor="repository">Repository URL</label>

          <div className="dm-form-input">

            <GitFork size={22} />

            <input
              id="repository"
              type="url"
              required
              placeholder="https://github.com/owner/repository"
              value={repository}
              onChange={(event) => setRepository(event.target.value)}
            />

          </div>


          <label htmlFor="decision">Engineering decision</label>

          <textarea
            id="decision"
            required
            rows={9}
            placeholder="Describe the proposed change, its objective, and technical constraints..."
            value={decision}
            onChange={(event) => setDecision(event.target.value)}
          />

          <div className="dm-form-helper">

            <button
              type="button"
              onClick={() => setDecision(
                "Replace the existing in-memory caching mechanism with Redis. " +
                "Identify affected modules, dependency changes, migration risks, " +
                "and the required implementation and testing strategy."
              )}
            >
              Use an example decision
            </button>

            <span>{decision.length} characters</span>

          </div>


          {error && (

            <div className="dm-error">

              <CircleAlert size={20} />

              {error}

            </div>

          )}


          <div className="dm-form-actions">

            <Link to="/dashboard" className="dm-secondary-btn">

              Cancel

            </Link>

            <button
              className="dm-primary-btn"
              type="submit"
              disabled={submitting}
            >

              {submitting ? (

                <>

                  <LoaderCircle size={20} className="dm-spin" />

                  Submitting...

                </>

              ) : (

                <>

                  Run engineering analysis

                  <ArrowUpRight size={20} />

                </>

              )}

            </button>

          </div>

        </form>


        <aside className="dm-panel dm-analysis-guide">

          <h2>What Decimeth analyzes</h2>

          {capabilities.map(({ icon: Icon, title, description }) => (

            <div className="dm-capability" key={title}>

              <div className="dm-module-icon">
                <Icon size={24} />
              </div>

              <div>

                <h3>{title}</h3>

                <p>{description}</p>

              </div>

            </div>

          ))}

          <div className="dm-guide-note">

            Analysis duration depends on repository size and inference speed.

          </div>

        </aside>

      </div>

    </motion.div>

  );

}