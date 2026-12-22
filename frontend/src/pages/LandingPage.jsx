
import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';

import {
  motion,
  useScroll,
  useSpring,
  useReducedMotion,
  AnimatePresence,
} from 'framer-motion';

import {
  ArrowRight,
  ArrowUpRight,
  Code as Code2,
  GitBranch,
  ShieldCheck,
  FileText,
  GitFork as Github,
  MessageSquare as Slack,
  Network,
  LayoutDashboard,
  Folder as FolderGit2,
  Search,
  CircleCheck as CheckCircle2,
  ChevronRight,
  Menu,
  X,
  FlaskConical,
  Activity,
  Fingerprint,
} from 'lucide-react';

import '../styles/landing.css';
import '../styles/brand-motion.css';

const navigation = [
  { id: 'product', label: 'Product' },
  { id: 'workflow', label: 'How it works' },
  { id: 'research', label: 'Research' },
  { id: 'integrations', label: 'Integrations' },
];

const features = [
  {
    icon: Code2,
    title: 'Repository understanding',
    description:
      'Understand relevant source code, functions, modules and technical relationships through hybrid retrieval.',
  },
  {
    icon: Network,
    title: 'Impact intelligence',
    description:
      'Identify directly affected files, dependent components and potential regression exposure before implementation.',
  },
  {
    icon: ShieldCheck,
    title: 'Evidence verification',
    description:
      'Trace technical findings back to actual repository files, source lines and dependency paths.',
  },
  {
    icon: FileText,
    title: 'Implementation planning',
    description:
      'Turn engineering decisions into structured implementation steps, effort estimates, testing and risk analysis.',
  },
];

const workflow = [
  {
    icon: Github,
    title: 'Connect your repository',
    description:
      'Select a public GitHub repository and establish the source context for your engineering decision.',
    example: 'github.com/team/project',
    detail: 'Repository selected',
  },
  {
    icon: Code2,
    title: 'Describe your decision',
    description:
      'Explain what you intend to change, including technical requirements and constraints.',
    example: 'Introduce Redis caching for document history.',
    detail: 'Preserve MongoDB as the source of truth.',
  },
  {
    icon: Network,
    title: 'Understand the impact',
    description:
      'Retrieve relevant source code and identify dependency relationships and potential affected components.',
    example: 'services/versionHistory.ts',
    detail: 'Dependency and source evidence identified',
  },
  {
    icon: FileText,
    title: 'Review your engineering report',
    description:
      'Inspect implementation recommendations, verified evidence, risks, tests and deployment considerations.',
    example: 'Engineering Decision Report',
    detail: 'Review findings before implementation',
  },
];

const previewContent = {
  Impact: {
    heading: 'Potential impact',
    rows: [
      ['services/cache.ts', 'Direct impact'],
      ['routes/documents.ts', 'Dependent file'],
      ['models/document.ts', 'Supporting dependency'],
    ],
  },
  Evidence: {
    heading: 'Repository evidence',
    rows: [
      ['cache.ts · Lines 18–42', 'Source match'],
      ['documents.ts → cache.ts', 'Dependency'],
      ['Storage configuration', 'Review required'],
    ],
  },
  Plan: {
    heading: 'Implementation plan',
    rows: [
      ['Introduce cache abstraction', 'Implementation'],
      ['Validate cache invalidation', 'Testing'],
      ['Confirm database fallback', 'Deployment'],
    ],
  },
};

/* CUSTOM DECIMETH LOGO */

function DecimethMark({ size = 40 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        d="M8 5H19C28.5 5 35 11.5 35 20C35 24 33.5 27.5 31 30.5L6 9C4.5 7.5 5.8 5 8 5Z"
        fill="currentColor"
      />

      <path
        d="M6 14L27 32.5C24.5 34 22 35 18.5 35H9C7.3 35 6 33.7 6 32V14Z"
        fill="#A5ABB5"
      />
    </svg>
  );
}

function Brand() {
  return (
    <a
      href="#home"
      className="brand"
      aria-label="Decimeth home"
    >
      <span className="brand-symbol">
        <DecimethMark />
      </span>

      <span>Decimeth</span>
    </a>
  );
}

/* SCROLL ANIMATION */

function Reveal({
  children,
  className = '',
  delay = 0,
}) {
  const reducedMotion = useReducedMotion();

  return (
    <motion.div
      className={className}
      initial={
        reducedMotion
          ? false
          : { opacity: 0, y: 35 }
      }
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.1 }}
      transition={{
        duration: reducedMotion ? 0 : 0.8,
        delay: reducedMotion ? 0 : delay,
        ease: [0.22, 1, 0.36, 1],
      }}
    >
      {children}
    </motion.div>
  );
}

/* UPDATED NAVIGATION */

function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [activeSection, setActiveSection] = useState('');
  const [scrolled, setScrolled] = useState(false);

  const reducedMotion = useReducedMotion();

  useEffect(() => {
    let frame = 0;

    const updateNavigation = () => {
      frame = 0;

      setScrolled(window.scrollY > 15);

      let currentSection = '';

      const navbarHeight =
        document.querySelector('.navbar')?.offsetHeight || 94;

      navigation.forEach(({ id }) => {
        const section = document.getElementById(id);

        if (
          section &&
          section.getBoundingClientRect().top <=
            navbarHeight + 150
        ) {
          currentSection = id;
        }
      });

      setActiveSection(currentSection);
    };

    const handleScroll = () => {
      if (!frame) {
        frame = requestAnimationFrame(updateNavigation);
      }
    };

    updateNavigation();

    window.addEventListener('scroll', handleScroll, {
      passive: true,
    });

    window.addEventListener('resize', handleScroll);

    return () => {
      window.removeEventListener('scroll', handleScroll);
      window.removeEventListener('resize', handleScroll);

      if (frame) cancelAnimationFrame(frame);
    };
  }, []);

  return (
    <header className={`navbar ${scrolled ? 'scrolled' : ''}`}>

      <div className="navbar-inner">

        <Brand />

        <nav
          className="desktop-navigation"
          aria-label="Main navigation"
        >

          {navigation.map(({ id, label }) => (

            <a
              key={id}
              href={`#${id}`}
              className={
                activeSection === id
                  ? 'nav-link active'
                  : 'nav-link'
              }
              aria-current={
                activeSection === id ? 'location' : undefined
              }
              onClick={() => setActiveSection(id)}
            >

              {label}

              {activeSection === id && (
                <motion.span
                  className="nav-active-indicator"
                  layoutId="decimeth-nav-indicator"
                  transition={{
                    duration: reducedMotion ? 0 : 0.3,
                    ease: 'easeOut',
                  }}
                />
              )}

            </a>

          ))}

        </nav>

        <div className="navbar-actions">

          <Link to="/login" className="login-button">
            Log in
          </Link>

          <Link
            to="/register"
            className="primary-button nav-cta"
          >
            Sign up
            <ArrowUpRight size={22} />
          </Link>

        </div>

        <button
          className="mobile-menu-button"
          onClick={() => setMenuOpen(!menuOpen)}
          aria-expanded={menuOpen}
          aria-label={menuOpen ? 'Close menu' : 'Open menu'}
        >
          {menuOpen ? <X /> : <Menu />}
        </button>

      </div>

      <AnimatePresence>

        {menuOpen && (

          <motion.nav
            className="mobile-navigation"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
          >

            {navigation.map(({ id, label }) => (

              <a
                key={id}
                href={`#${id}`}
                className={
                  activeSection === id ? 'active' : ''
                }
                onClick={() => {
                  setActiveSection(id);
                  setMenuOpen(false);
                }}
              >
                {label}
              </a>

            ))}

            <Link
              to="/login"
              onClick={() => setMenuOpen(false)}
            >
              Log in
            </Link>

            <Link
              to="/register"
              onClick={() => setMenuOpen(false)}
            >
              Sign up
            </Link>

          </motion.nav>

        )}

      </AnimatePresence>

    </header>
  );
}

/* DASHBOARD PREVIEW */

function DashboardPreview() {
  const [activeTab, setActiveTab] = useState('Impact');

  const menu = [
    { icon: LayoutDashboard, label: 'Overview' },
    { icon: FolderGit2, label: 'Repositories' },
    { icon: Network, label: 'Impact analysis' },
    { icon: ShieldCheck, label: 'Evidence' },
    { icon: FileText, label: 'Reports' },
  ];

  return (
    <div className="preview-window">

      <div className="preview-titlebar">

        <div className="window-controls">
          <span />
          <span />
          <span />
        </div>

        <span>Decimeth / Decision workspace</span>

        <span className="preview-caption">
          Illustrative preview
        </span>

      </div>

      <div className="preview-layout">

        <aside className="preview-sidebar">

          <div className="preview-brand">
            <DecimethMark size={24} />
            Decimeth
          </div>

          {menu.map(({ icon: Icon, label }) => (

            <div
              key={label}
              className={
                label === 'Impact analysis'
                  ? 'preview-menu selected'
                  : 'preview-menu'
              }
            >
              <Icon size={17} />
              {label}
            </div>

          ))}

        </aside>

        <div className="preview-main">

          <div className="preview-breadcrumb">

            <Github size={16} />

            syncspace / engineering decision

          </div>

          <h3>Introduce Redis caching</h3>

          <p>
            Improve document-history performance while
            retaining MongoDB as the source of truth.
          </p>

          <div className="preview-tabs">

            {Object.keys(previewContent).map((tab) => (

              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={activeTab === tab ? 'active' : ''}
                aria-pressed={activeTab === tab}
              >
                {tab}
              </button>

            ))}

          </div>

          <AnimatePresence mode="wait">

            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -5 }}
              transition={{ duration: 0.25 }}
              className="preview-analysis"
            >

              <div className="preview-analysis-heading">

                <Activity size={20} />

                {previewContent[activeTab].heading}

              </div>

              {previewContent[activeTab].rows.map(
                ([file, detail]) => (

                  <div className="preview-file" key={file}>

                    <div>
                      <FileText size={17} />
                      <span>{file}</span>
                    </div>

                    <span className="file-status">
                      {detail}
                    </span>

                  </div>

                )
              )}

            </motion.div>

          </AnimatePresence>

          <div className="preview-footer">

            <ShieldCheck size={17} />

            AI-generated findings require engineering review.

          </div>

        </div>

      </div>

    </div>
  );
}

/* SECTION 1 — HERO */

function HeroSection() {
  const handlePointer = (event) => {
    const bounds =
      event.currentTarget.getBoundingClientRect();

    event.currentTarget.style.setProperty(
      '--mouse-x',
      `${event.clientX - bounds.left}px`
    );

    event.currentTarget.style.setProperty(
      '--mouse-y',
      `${event.clientY - bounds.top}px`
    );
  };

  return (
    <section
      className="landing-section hero-section"
      id="home"
      onPointerMove={handlePointer}
    >

      <div className="hero-grid" />
      <div className="hero-spotlight" />

      <div className="section-container hero-container">

        <Reveal className="hero-content">

          <div className="eyebrow hero-eyebrow">

            <span className="status-dot" />

            ENGINEERING DECISION INTELLIGENCE

          </div>

          <h1>
            Know what changes.
            <br />
            <em>Before you change it.</em>
          </h1>

          <p className="hero-description">
            Transform engineering decisions into
            repository-grounded impact assessments,
            verified evidence and actionable
            implementation plans.
          </p>

          <div className="hero-buttons">

            <Link to="/register" className="primary-button">
              Try Decimeth
              <ArrowUpRight size={21} />
            </Link>

            <a href="#workflow" className="secondary-button">
              Explore the workflow
              <ArrowRight size={20} />
            </a>

          </div>

        </Reveal>

      </div>

    </section>
  );
}

/* SECTION 2 — PRODUCT */

function ProductSection() {
  return (
    <section
      className="landing-section product-section"
      id="product"
    >

      <div className="section-container">

        <Reveal className="section-heading">

          <p className="eyebrow">THE PRODUCT</p>

          <h2>
            Engineering complexity.
            <br />
            <em>Made understandable.</em>
          </h2>

          <p>
            A complete intelligence layer for
            understanding potential software changes
            before they reach production.
          </p>

        </Reveal>

        <Reveal className="product-preview" delay={0.1}>
          <DashboardPreview />
        </Reveal>

        <div className="feature-grid">

          {features.map(
            ({ icon: Icon, title, description }, index) => (

              <Reveal
                key={title}
                className="feature-card"
                delay={index * 0.07}
              >

                <div className="feature-icon">
                  <Icon size={29} strokeWidth={1.6} />
                </div>

                <h3>{title}</h3>
                <p>{description}</p>

                {index === 0 && (
                  <div className="feature-code">
                    <span>repository / source</span>

                    <pre>
                      {'async function getHistory(id) {\n'}
                      {'  const cached = await cache.get(id);\n'}
                      {'  return cached ?? database.find(id);\n'}
                      {'}'}
                    </pre>
                  </div>
                )}

                {index === 1 && (
                  <div className="dependency-mini">

                    <div className="dependency-node">
                      <Code2 size={18} />
                      Proposed change
                    </div>

                    <div className="dependency-line" />

                    <div className="dependency-children">
                      <span>Services</span>
                      <span>API</span>
                      <span>Database</span>
                    </div>

                  </div>
                )}

                {index === 2 && (
                  <div className="evidence-mini">

                    <CheckCircle2 size={20} />

                    <span>Source content matched</span>

                    <span className="evidence-label">
                      Example
                    </span>

                  </div>
                )}

                {index === 3 && (
                  <div className="plan-mini">

                    <span>Implement</span>
                    <ChevronRight size={15} />
                    <span>Validate</span>
                    <ChevronRight size={15} />
                    <span>Deploy</span>

                  </div>
                )}

              </Reveal>

            )
          )}

        </div>

      </div>

    </section>
  );
}

/* SECTION 3 — WORKFLOW */

function WorkflowSection() {
  const [activeStep, setActiveStep] = useState(0);

  const selected = workflow[activeStep];
  const StepIcon = selected.icon;

  return (
    <section
      className="landing-section workflow-section"
      id="workflow"
    >

      <div className="section-container">

        <Reveal className="section-heading split-heading">

          <div>

            <p className="eyebrow">HOW IT WORKS</p>

            <h2>
              One decision.
              <br />
              <em>A clearer direction.</em>
            </h2>

          </div>

          <p>
            Explore the journey from a proposed
            engineering change to a structured
            technical assessment.
          </p>

        </Reveal>

        <Reveal className="workflow-grid">

          <div className="workflow-steps">

            {workflow.map((step, index) => (

              <button
                key={step.title}
                onClick={() => setActiveStep(index)}
                className={
                  activeStep === index
                    ? 'workflow-step active'
                    : 'workflow-step'
                }
                aria-pressed={activeStep === index}
              >

                <span className="step-number">
                  {String(index + 1).padStart(2, '0')}
                </span>

                <div>
                  <h3>{step.title}</h3>
                  <p>{step.description}</p>
                </div>

                <ChevronRight size={20} />

              </button>

            ))}

          </div>

          <div className="workflow-visual">

            <div className="visual-titlebar">

              <div className="window-controls">
                <span />
                <span />
                <span />
              </div>

              Illustrative workflow

            </div>

            <AnimatePresence mode="wait">

              <motion.div
                key={activeStep}
                initial={{ opacity: 0, x: 18 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -18 }}
                transition={{
                  duration: 0.3,
                  ease: 'easeOut',
                }}
                className="workflow-preview"
              >

                <div className="workflow-icon">
                  <StepIcon size={42} strokeWidth={1.5} />
                </div>

                <h3>{selected.title}</h3>

                <div className="example-field">

                  <StepIcon size={20} />
                  {selected.example}

                </div>

                <div className="example-detail">

                  <CheckCircle2 size={19} />
                  {selected.detail}

                </div>

                <div className="workflow-progress">

                  {workflow.map((step, index) => (

                    <span
                      key={step.title}
                      className={
                        index <= activeStep ? 'filled' : ''
                      }
                    />

                  ))}

                </div>

              </motion.div>

            </AnimatePresence>

          </div>

        </Reveal>

      </div>

    </section>
  );
}

/* SECTION 4 — RESEARCH */

function ResearchSection() {
  const research = [
    {
      icon: Search,
      title: 'Hybrid retrieval',
      detail:
        'Dense semantic search + BM25 + reciprocal rank fusion',
    },
    {
      icon: GitBranch,
      title: 'Structural impact ranking',
      detail:
        'Retrieval relevance, dependency propagation and static signals',
    },
    {
      icon: Fingerprint,
      title: 'Evidence verification',
      detail:
        'Source-line matching and dependency validation',
    },
    {
      icon: FlaskConical,
      title: 'Comparative evaluation',
      detail:
        'Historical GitHub commits, retrieval benchmarks and ablation studies',
    },
  ];

  return (
    <section
      className="landing-section research-section"
      id="research"
    >

      <div className="section-container">

        <Reveal className="section-heading">

          <p className="eyebrow">UNDER THE HOOD</p>

          <h2>
            Intelligence backed by
            <br />
            <em>repository evidence.</em>
          </h2>

          <p>
            Decimeth combines information retrieval,
            structural analysis and AI reasoning to
            support transparent engineering decisions.
          </p>

        </Reveal>

        <div className="research-grid">

          <div className="research-stack">

            {research.map(
              ({ icon: Icon, title, detail }, index) => (

                <Reveal
                  key={title}
                  className="research-layer"
                  delay={index * 0.1}
                >

                  <Icon size={30} strokeWidth={1.6} />

                  <div>
                    <h3>{title}</h3>
                    <p>{detail}</p>
                  </div>

                  <ChevronRight size={19} />

                </Reveal>

              )
            )}

          </div>

          <Reveal className="research-explanation">

            <FlaskConical size={44} strokeWidth={1.3} />

            <h3>
              Designed to be evaluated,
              not just demonstrated.
            </h3>

            <p>
              Compare retrieval strategies and analyze
              the contribution of individual ranking
              components through benchmark experiments
              and ablation studies.
            </p>

            <div className="research-metrics">

              {[
                'Precision',
                'Recall',
                'F1 Score',
                'MRR',
                'nDCG',
              ].map((metric) => (

                <span key={metric}>
                  {metric}
                </span>

              ))}

            </div>

            <div className="research-note">

              <ShieldCheck size={24} />

              Evidence verification improves traceability.
              Recommendations still require human
              engineering review.

            </div>

          </Reveal>

        </div>

      </div>

    </section>
  );
}

/* SECTION 5 — INTEGRATIONS */

function IntegrationsSection() {
  return (
    <section
      className="landing-section integrations-section"
      id="integrations"
    >

      <div className="section-container">

        <Reveal className="section-heading">

          <p className="eyebrow">
            BUILT FOR YOUR WORKFLOW
          </p>

          <h2>
            Your existing tools.
            <br />
            <em>More informed decisions.</em>
          </h2>

        </Reveal>

        <div className="integrations-grid">

          <Reveal className="integration-card">

            <div className="integration-icon">
              <Github size={37} />
            </div>

            <div>

              <h3>GitHub</h3>

              <p>
                Connect with your GitHub account,
                discover repositories and analyze
                proposed engineering changes.
              </p>

            </div>

          </Reveal>

          <Reveal
            className="integration-card"
            delay={0.1}
          >

            <div className="integration-icon">
              <Slack size={37} />
            </div>

            <div>

              <h3>Slack</h3>

              <p>
                Submit engineering decisions from
                your team channel and receive
                detailed technical reports.
              </p>

            </div>

          </Reveal>

        </div>

        <Reveal className="final-cta">

          <div>

            <h3>
              Make your next change
              <br />
              <em>with more context.</em>
            </h3>

            <p>
              Start with a repository and
              an engineering decision.
            </p>

          </div>

          <Link
            to="/register"
            className="primary-button"
          >
            Get started
            <ArrowUpRight size={22} />
          </Link>

        </Reveal>

        <footer className="landing-footer">

          <div>
            <Brand />
            <p>Engineering decision intelligence.</p>
          </div>

          <div className="footer-links">

            <a href="#product">Product</a>

            <a href="#research">Research</a>

            <Link to="/login">Log in</Link>

            <a href="#home">Back to top ↑</a>

          </div>

          <span className="copyright">
            © {new Date().getFullYear()} Decimeth
          </span>

        </footer>

      </div>

    </section>
  );
}

/* MAIN LANDING PAGE */

export default function LandingPage() {

  const { scrollYProgress } = useScroll();

  const progress = useSpring(scrollYProgress, {
    stiffness: 100,
    damping: 25,
    restDelta: 0.001,
  });

  return (
    <div className="landing">

      <motion.div
        className="scroll-progress"
        style={{ scaleX: progress }}
      />

      <Navbar />

      <main>
        <HeroSection />
        <ProductSection />
        <WorkflowSection />
        <ResearchSection />
        <IntegrationsSection />
      </main>

    </div>
  );
}   
