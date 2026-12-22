import { useEffect, useState } from "react";

import {
  NavLink,
  Link,
  Routes,
  Route,
  useNavigate,
  useLocation
} from "react-router-dom";

import {
  LayoutDashboard,
  Folder,
  Plus,
  History,
  FileText,
  FlaskConical,
  Plug,
  Settings,
  LogOut,
  ArrowUpRight,
  ArrowRight,
  Activity,
  Clock,
  CircleCheck,
  CircleAlert,
  GitFork,
  ShieldCheck,
  Network,
  Menu,
  X,
  RefreshCw,
  ChevronRight,
  LoaderCircle
} from "lucide-react";

import { motion } from "framer-motion";

import { apiRequest, authAPI } from "../services/api";

import {
  RepositoriesPage,
  NewAnalysisPage,
  AnalysisStatusPage
} from "./WorkspacePages";

import "@fontsource-variable/manrope";
import "@fontsource-variable/space-grotesk";


import {
  HistoryPage,
  ReportLibraryPage,
  ResearchPage,
  IntegrationsPage,
  SettingsPage
} from "./ManagementPages";

import DecisionLab from "./DecisionLab";
import "../styles/dashboard.css";
import "../styles/workspace-upgrade.css";


function DecimethMark({ size = 36 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48">
      <path
        d="M9 5H23C35 5 43 13 43 24C43 28.7 41.4 32.4 38.5 35.5L7 9C5.5 7.5 6.5 5 9 5Z"
        fill="currentColor"
      />

      <path
        d="M7 15L34.5 39C31.2 41.6 27.1 43 22 43H11C8.8 43 7 41.2 7 39Z"
        fill="#A4AAB5"
      />
    </svg>
  );
}


const navigation = [
  {
    title: "Workspace",
    items: [
      { label: "Overview", icon: LayoutDashboard, path: "/dashboard" },
      { label: "Repositories", icon: Folder, path: "/dashboard/repositories" },
      { label: "New Analysis", icon: Plus, path: "/dashboard/new" },
      { label: "Analysis History", icon: History, path: "/dashboard/history" },
      { label: "Reports", icon: FileText, path: "/dashboard/reports" }
    ]
  },
  {
    title: "Intelligence",
    items: [
      { label: "Research Analytics", icon: FlaskConical, path: "/dashboard/research" },
      { label: "Decision Lab", icon: FlaskConical, path: "/dashboard/decision-lab" }
    ]
  },
  {
    title: "Management",
    items: [
      { label: "Integrations", icon: Plug, path: "/dashboard/integrations" },
      { label: "Settings", icon: Settings, path: "/dashboard/settings" }
    ]
  }
];


function Sidebar({ user, open, onClose, onLogout }) {

  return (
    <aside className={`dm-sidebar ${open ? "dm-sidebar-open" : ""}`}>

      <Link to="/dashboard" className="dm-brand">
        <DecimethMark />
        <span>Decimeth</span>
      </Link>

      <div className="dm-workspace-selector">

        <div className="dm-workspace-icon">
          <GitFork size={21} />
        </div>

        <div>
          <strong>Personal workspace</strong>
          <small>Engineering intelligence</small>
        </div>

      </div>

      <nav className="dm-navigation">

        {navigation.map((group) => (

          <div className="dm-nav-group" key={group.title}>

            <p className="dm-nav-heading">{group.title}</p>

            {group.items.map(({ label, icon: Icon, path }) => (

              <NavLink
                key={path}
                to={path}
                end={path === "/dashboard"}
                onClick={onClose}
                className={({ isActive }) =>
                  `dm-nav-link ${isActive ? "dm-active" : ""}`
                }
              >
                <Icon size={21} />
                <span>{label}</span>
              </NavLink>

            ))}

          </div>

        ))}

      </nav>

      <div className="dm-sidebar-bottom">

        <div className="dm-user">

          {user.avatar_url ? (

            <img
              src={user.avatar_url}
              alt="Profile"
              className="dm-avatar"
            />

          ) : (

            <div className="dm-avatar">
              {(user.name || user.email || "U").charAt(0).toUpperCase()}
            </div>

          )}

          <div className="dm-user-details">
            <strong>{user.name || "Developer"}</strong>
            <small>{user.email}</small>
          </div>

        </div>

        <button className="dm-logout" onClick={onLogout}>
          <LogOut size={19} />
          Log out
        </button>

      </div>

    </aside>
  );

}


function Header({ onMenu, health }) {

  const location = useLocation();

  const activePage = navigation
    .flatMap((group) => group.items)
    .find((item) => item.path === location.pathname);

  return (

    <header className="dm-header">

      <div className="dm-breadcrumb">

        <button
          className="dm-menu-button"
          onClick={onMenu}
          aria-label="Open navigation"
        >
          <Menu size={24} />
        </button>

        <span>Workspace</span>
        <ChevronRight size={16} />
        <strong>{activePage?.label || "Analysis"}</strong>

      </div>

      <div className="dm-header-actions">

        <div className="dm-system-status">

          <span className={`dm-status-dot ${health}`} />

          {health === "online"
            ? "API connected"
            : health === "offline"
            ? "API unavailable"
            : "Connecting"}

        </div>

        <Link to="/dashboard/new" className="dm-primary-btn">
          <Plus size={19} />
          New analysis
        </Link>

      </div>

    </header>

  );

}


function StatCard({ label, value, icon: Icon, description, index }) {

  return (

    <motion.div
      className="dm-stat-card"
      initial={{ opacity: 0, y: 18 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08, duration: 0.4 }}
      whileHover={{ y: -4 }}
    >

      <div className="dm-stat-top">

        <span>{label}</span>

        <div className="dm-stat-icon">
          <Icon size={22} />
        </div>

      </div>

      <div className="dm-stat-value">{value ?? 0}</div>

      <p>{description}</p>

    </motion.div>

  );

}


function Overview({ user }) {

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const navigate = useNavigate();


  async function loadDashboard() {

    setLoading(true);
    setError("");

    try {

      const response = await apiRequest("/api/dashboard");
      setData(response);

    } catch (err) {

      if (err.status === 401) {

        navigate("/login", { replace: true });
        return;

      }

      setError(err.message || "Unable to load dashboard.");

    } finally {

      setLoading(false);

    }

  }


  useEffect(() => {
    loadDashboard();
  }, []);


  const stats = data?.statistics || {};
  const analyses = data?.recent_analyses || [];

  const total = stats.total_analyses || 0;
  const completed = stats.completed_analyses || 0;
  const failed = stats.failed_analyses || 0;
  const active = stats.active_analyses || 0;

  const completionRate = total
    ? Math.round(completed / total * 100)
    : 0;


  return (

    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="dm-overview"
    >

      <div className="dm-page-heading">

        <div>

          <h1>
            Welcome back, {user.name?.split(" ")[0] || "Developer"}
          </h1>

          <p>
            Understand the impact of your engineering decisions.
          </p>

        </div>

        <button
          className="dm-secondary-btn"
          onClick={loadDashboard}
        >
          <RefreshCw size={18} className={loading ? "dm-spin" : ""} />
          Refresh
        </button>

      </div>


      <section className="dm-hero">

        <div className="dm-hero-grid" />

        <div className="dm-hero-content">

          <h2>
            Make your next decision
            <br />
            <em>with clarity.</em>
          </h2>

          <p>
            Analyze repository dependencies, identify affected components,
            and generate evidence-grounded engineering reports.
          </p>

          <Link to="/dashboard/new" className="dm-primary-btn">
            Start an analysis
            <ArrowUpRight size={20} />
          </Link>

        </div>

        <div className="dm-hero-visual" aria-hidden="true">

          <div className="dm-orbit dm-orbit-one" />
          <div className="dm-orbit dm-orbit-two" />
          <div className="dm-orbit dm-orbit-three" />

          <div className="dm-visual-node dm-node-one">
            <GitFork size={25} />
          </div>

          <div className="dm-visual-node dm-node-two">
            <Network size={25} />
          </div>

          <div className="dm-visual-node dm-node-three">
            <ShieldCheck size={25} />
          </div>

          <div className="dm-visual-core">
            <DecimethMark size={67} />
          </div>

        </div>

      </section>


      {error && (
        <div className="dm-error">
          <CircleAlert size={20} />
          {error}
          <button onClick={loadDashboard}>Try again</button>
        </div>
      )}


      {loading ? (

        <div className="dm-loading-inline">
          <LoaderCircle className="dm-spin" />
          Loading workspace statistics...
        </div>

      ) : !error && (

        <>

          <section className="dm-stats-grid">

            <StatCard
              label="Total analyses"
              value={total}
              icon={Activity}
              description="All engineering decisions"
              index={0}
            />

            <StatCard
              label="Completed"
              value={completed}
              icon={CircleCheck}
              description="Reports generated"
              index={1}
            />

            <StatCard
              label="Repositories"
              value={stats.repositories_analyzed}
              icon={GitFork}
              description="Repositories analyzed"
              index={2}
            />

            <StatCard
              label="In progress"
              value={active}
              icon={Clock}
              description="Active analysis jobs"
              index={3}
            />

          </section>


          <section className="dm-insights-grid">

            <div className="dm-panel">

              <div className="dm-panel-header">

                <div>
                  <h3>Analysis activity</h3>
                  <p>Your engineering analysis outcomes</p>
                </div>

                <Activity size={23} />

              </div>

              <div className="dm-completion">
                <strong>{completionRate}%</strong>
                <span>Completion rate</span>
              </div>

              <div className="dm-progress-bar">

                <div
                  className="dm-progress-completed"
                  style={{
                    width: `${total ? completed / total * 100 : 0}%`
                  }}
                />

                <div
                  className="dm-progress-active"
                  style={{
                    width: `${total ? active / total * 100 : 0}%`
                  }}
                />

                <div
                  className="dm-progress-failed"
                  style={{
                    width: `${total ? failed / total * 100 : 0}%`
                  }}
                />

              </div>

              <div className="dm-legend">

                <span>
                  <i className="dm-legend-completed" />
                  Completed: {completed}
                </span>

                <span>
                  <i className="dm-legend-active" />
                  Active: {active}
                </span>

                <span>
                  <i className="dm-legend-failed" />
                  Failed: {failed}
                </span>

              </div>

            </div>


            <div className="dm-panel">

              <div className="dm-panel-header">

                <div>
                  <h3>Repository connection</h3>
                  <p>Connect your engineering workflow</p>
                </div>

                <GitFork size={23} />

              </div>

              <div className="dm-connection">

                <div className="dm-connection-icon">
                  <GitFork size={28} />
                </div>

                <div>
                  <strong>GitHub</strong>

                  <p>
                    {user.github_connected
                      ? `Connected as ${user.github_username || "GitHub user"}`
                      : "Not connected to your account"}
                  </p>
                </div>

                <span
                  className={`dm-connection-indicator ${
                    user.github_connected ? "connected" : ""
                  }`}
                />

              </div>

              <Link to="/dashboard/repositories" className="dm-text-link">
                Manage repositories
                <ArrowRight size={18} />
              </Link>

            </div>

          </section>

        </>

      )}


      <section className="dm-panel dm-recent-panel">

        <div className="dm-panel-header">

          <div>
            <h3>Recent analyses</h3>
            <p>Track your latest engineering decisions.</p>
          </div>

          <Link to="/dashboard/history" className="dm-secondary-btn">
            View history
            <ArrowRight size={18} />
          </Link>

        </div>


        {loading ? (

          <div className="dm-loading-inline">
            Loading analyses...
          </div>

        ) : error ? (

          <p>Unable to retrieve recent analyses.</p>

        ) : analyses.length === 0 ? (

          <div className="dm-empty-state">

            <div className="dm-empty-icon">
              <FileText size={32} />
            </div>

            <h3>No analyses yet</h3>

            <p>
              Submit an engineering decision to generate your first report.
            </p>

            <Link to="/dashboard/new" className="dm-secondary-btn">
              <Plus size={18} />
              New analysis
            </Link>

          </div>

        ) : (

          <div className="dm-table-container">

            <table className="dm-table">

              <thead>
                <tr>
                  <th>Engineering decision</th>
                  <th>Repository</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th>Report</th>
                </tr>
              </thead>

              <tbody>

                {analyses.map((analysis, index) => (

                  <tr key={analysis.id || analysis.job_id || index}>

                    <td className="dm-decision-cell">
                      {analysis.decision}
                    </td>

                    <td>
                      {(analysis.repository || "")
                        .replace(/\/$/, "")
                        .split("/")
                        .slice(-2)
                        .join("/")}
                    </td>

                    <td>

                      <span
                        className={`dm-job-status dm-job-${analysis.status}`}
                      >
                        <span />
                        {analysis.status}
                      </span>

                    </td>

                    <td>
                      {analysis.created_at
                        ? new Date(analysis.created_at).toLocaleDateString("en-IN")
                        : "—"}
                    </td>

                    <td>

                      <Link
                        className="dm-table-link"
                        to={`/dashboard/analysis/${analysis.id || analysis.job_id}`}
                        aria-label="Open analysis"
                      >
                        <ArrowUpRight size={19} />
                      </Link>

                    </td>

                  </tr>

                ))}

              </tbody>

            </table>

          </div>

        )}

      </section>

      <footer className="dm-footer">
        Decimeth Engineering Intelligence
      </footer>

    </motion.div>

  );

}


function UpcomingPage({ title }) {

  return (

    <section className="dm-panel dm-upcoming">

      <div className="dm-empty-icon">
        <Activity size={30} />
      </div>

      <h1>{title}</h1>

      <p>This module is pending implementation.</p>

      <Link to="/dashboard" className="dm-secondary-btn">
        Back to overview
      </Link>

    </section>

  );

}


export default function Dashboard() {

  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [health, setHealth] = useState("checking");

  const navigate = useNavigate();


  useEffect(() => {

    let mounted = true;

    async function initialize() {

      try {

        const response = await authAPI.me();

        if (!response.user) {

          navigate("/login", { replace: true });
          return;

        }

        if (mounted) setUser(response.user);

      } catch (err) {

        if (err.status === 401 || err.status === 422) {

          navigate("/login", { replace: true });

        } else if (mounted) {

          setError(err.message || "Unable to load session.");

        }

      } finally {

        if (mounted) setLoading(false);

      }

    }


    async function checkHealth() {

      try {

        const response = await fetch("/health");

        if (mounted) {
          setHealth(response.ok ? "online" : "offline");
        }

      } catch {

        if (mounted) setHealth("offline");

      }

    }


    initialize();
    checkHealth();

    const timer = setInterval(checkHealth, 30000);

    return () => {

      mounted = false;
      clearInterval(timer);

    };

  }, [navigate]);


  async function logout() {

    try {

      await authAPI.logout();

      navigate("/login", { replace: true });

    } catch (err) {

      alert(err.message || "Logout failed.");

    }

  }


  if (loading) {

    return (

      <div className="dm-full-loader">

        <DecimethMark size={62} />

        <LoaderCircle size={26} className="dm-spin" />

        <p>Preparing your workspace...</p>

      </div>

    );

  }


  if (error) {

    return (

      <div className="dm-full-loader">

        <CircleAlert size={40} />

        <h2>{error}</h2>

        <button
          className="dm-primary-btn"
          onClick={() => window.location.reload()}
        >
          Retry
        </button>

      </div>

    );

  }


  if (!user) return null;


  return (

    <div className="dm-app">

      {sidebarOpen && (

        <button
          className="dm-mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        >
          <X />
        </button>

      )}

      <Sidebar
        user={user}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onLogout={logout}
      />

      <div className="dm-main">

        <Header
          health={health}
          onMenu={() => setSidebarOpen(true)}
        />

        <main className="dm-content">

          <Routes>

            <Route
              index
              element={<Overview user={user} />}
            />

            <Route
              path="repositories"
              element={<RepositoriesPage user={user} />}
            />

            <Route
              path="new"
              element={<NewAnalysisPage />}
            />

            <Route
              path="analysis/:jobId"
              element={<AnalysisStatusPage />}
            />

            <Route
              path="history"
              element={<HistoryPage />}
            />

            <Route
              path="reports"
              element={<ReportLibraryPage />}
            />

            <Route
              path="research"
              element={<ResearchPage />}
            />

            <Route
              path="integrations"
              element={<IntegrationsPage user={user} />}
            />

            <Route
              path="settings"
              element={<SettingsPage user={user} />}
            />

            <Route
              path="*"
              element={<UpcomingPage title="Page not found" />}
            />

          <Route path="decision-lab" element={<DecisionLab />} />
          </Routes>

        </main>

      </div>

    </div>

  );

}