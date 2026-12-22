# Decimeth

### Evidence-Grounded Engineering Decision Intelligence

Decimeth is an AI-powered engineering decision intelligence platform
that helps developers understand the potential impact of a software
engineering decision before implementing it.

By combining Retrieval-Augmented Generation (RAG), hybrid code retrieval,
static code analysis, dependency graph modeling, and AI reasoning,
Decimeth transforms natural-language engineering decisions into
structured, repository-aware implementation reports.

**Understand the impact before implementing the decision.**

[![Live Demo](https://img.shields.io/badge/Live-Demo-success)](https://decimeth.onrender.com)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![React](https://img.shields.io/badge/Frontend-React-61DAFB)
![Flask](https://img.shields.io/badge/Backend-Flask-black)
![AI](https://img.shields.io/badge/AI-NVIDIA-76B900)
![Deployment](https://img.shields.io/badge/Deployment-Render-purple)

## Live Application

**https://decimeth.onrender.com**

The application is hosted on Render's free tier. Initial requests
may experience cold-start delays.

## Overview

Software engineering decisions often affect multiple components
across a codebase. Understanding these relationships manually
becomes increasingly difficult as repositories grow.

Decimeth helps developers answer questions such as:

- Which files could be affected by an engineering decision?
- How are the affected components connected?
- What implementation changes should be investigated?
- What are the potential risks and regression areas?
- Which tests should be introduced or updated?
- What source-code evidence supports these recommendations?

Rather than generating recommendations solely from a language model,
Decimeth analyzes the actual repository and constructs evidence-grounded
context for engineering reasoning.

## Example Use Case

A developer submits a GitHub repository and an engineering decision:

**Repository**

https://github.com/pallets/flask

**Engineering Decision**

> Introduce distributed rate limiting for API endpoints while
> maintaining backward compatibility with existing authentication
> mechanisms.

Decimeth analyzes the repository and produces an engineering report
containing potentially affected files, dependency relationships,
implementation recommendations, architectural considerations,
risks, testing strategies, and supporting repository evidence.

## Key Features

### Engineering Intelligence

- Natural-language engineering decision analysis.
- Automated GitHub repository inspection.
- Repository-aware Retrieval-Augmented Generation.
- Hybrid semantic and keyword-based code retrieval.
- Static source-code analysis.
- Repository dependency graph construction.
- HEIR-based engineering impact ranking.
- Deterministic evidence verification.
- AI-assisted implementation recommendations.
- Risk assessment and testing strategies.

### Application Features

- User registration and JWT authentication.
- GitHub OAuth authentication.
- Engineering analysis dashboard.
- Interactive dependency graph visualization.
- Engineering decision comparison.
- Analysis history and report library.
- PDF and Markdown report export.
- Slack integration.

### Research Capabilities

- Historical Git-based dataset generation.
- Commit-specific repository snapshots.
- Controlled benchmark evaluation.
- Ablation studies.
- Retrieval diagnostics.
- Research analytics dashboard.

## System Architecture

```mermaid
flowchart TD
    A[React Web Application] --> C[Flask REST API]
    B[Slack Integration] --> C

    C --> D[Engineering Decision Parsing]
    D --> E[GitHub Repository Retrieval]

    E --> F[Source Code Chunking]
    E --> G[Static Code Analysis]

    F --> H[Cloudflare Embeddings]
    F --> I[BM25 Retrieval]

    H --> J[FAISS Vector Search]
    J --> K[Hybrid Retrieval]
    I --> K

    G --> L[Dependency Graph]

    K --> M[HEIR Impact Ranking]
    L --> M
    G --> M

    M --> N[Evidence-Enriched Context]
    N --> O[NVIDIA AI Reasoning]
    O --> P[Evidence Verification]
    P --> Q[Engineering Decision Report]

    Q --> R[Dashboard]
    Q --> S[PDF and Markdown Export]
    Q --> T[Slack Response]
```

## How It Works

Decimeth follows a ten-stage engineering analysis pipeline.

| Stage | Description |
|---|---|
| 1. Decision Parsing | Extracts engineering intent and requirements from natural language |
| 2. Repository Retrieval | Retrieves, processes, and indexes repository source code |
| 3. Static Code Analysis | Extracts structural and implementation information |
| 4. Dependency Graph Construction | Models relationships between repository components |
| 5. Impact Scope Resolution | Identifies potentially affected areas of the codebase |
| 6. HEIR Impact Ranking | Prioritizes potentially impacted source files |
| 7. Context Building | Constructs repository-grounded engineering context |
| 8. AI Engineering Reasoning | Generates structured implementation recommendations |
| 9. Evidence Verification | Validates recommendations against available source evidence |
| 10. Report Generation | Produces an actionable engineering decision report |

## Hybrid Engineering Impact Ranking (HEIR)

HEIR is Decimeth's engineering impact-ranking framework, designed
to identify and prioritize potentially affected components within
a software repository.

The framework combines four complementary signals:

- **Semantic Relevance:** Identifies source code conceptually related
  to the engineering decision.
- **Keyword Relevance:** Identifies exact terminology, identifiers,
  and source-code references.
- **Dependency Relevance:** Investigates relationships between
  potentially affected repository components.
- **Static Analysis Signals:** Incorporates structural characteristics
  extracted from source code.

Hybrid retrieval combines semantic and keyword rankings through
Reciprocal Rank Fusion.

HEIR further incorporates repository dependency relationships and
static-analysis signals to prioritize engineering impact candidates.

The resulting rankings guide evidence-enriched context construction
and AI-assisted engineering reasoning.

Ranking scores represent heuristic relevance signals rather than
calibrated probabilities or guaranteed impact predictions.

## Retrieval-Augmented Generation (RAG)

Decimeth implements a repository-aware RAG architecture to ground
engineering recommendations in actual source-code evidence.

The retrieval workflow consists of:

1. Repository retrieval and source-code extraction.
2. Source-code chunking and embedding generation.
3. Dense semantic retrieval using FAISS.
4. Sparse keyword retrieval using BM25.
5. Hybrid ranking using Reciprocal Rank Fusion.
6. Dependency-aware engineering impact ranking.
7. Evidence-enriched context construction.
8. AI-assisted engineering report generation.

This architecture reduces reliance on the language model's
pre-existing knowledge and provides codebase-specific context
for engineering recommendations.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, Framer Motion |
| Backend | Python, Flask |
| Production Server | Gunicorn |
| Authentication | JWT, GitHub OAuth |
| Database | SQLite, SQLAlchemy |
| Production Embeddings | Cloudflare Workers AI |
| Local Embeddings | Hugging Face Sentence Transformers |
| Embedding Model | BAAI BGE-small-en-v1.5 |
| Vector Search | FAISS |
| Keyword Retrieval | BM25 |
| Hybrid Retrieval | Reciprocal Rank Fusion |
| Dependency Analysis | NetworkX |
| AI Engineering Reasoning | NVIDIA API |
| Graph Visualization | React Flow |
| Collaboration | Slack |
| Report Generation | jsPDF, Markdown |
| Deployment | Render |
| Version Control | GitHub |

## Repository Caching

Decimeth implements a bounded, in-memory repository snapshot cache
to reduce redundant repository downloads and index construction.

The caching mechanism supports:

- Least Recently Used (LRU) eviction.
- Time-to-live expiration.
- Commit-specific snapshot isolation.
- Embedding-model-aware cache keys.
- Cache hit and miss statistics.
- Bounded cache capacity.

This improves repeated analysis efficiency while controlling
application memory consumption.

## Production Architecture

Decimeth supports both local and hosted embedding generation.

### Local Development

Local development supports Hugging Face Sentence Transformers
with the BGE-small-en-v1.5 embedding model.

### Cloud Deployment

The deployed application uses Cloudflare Workers AI for embedding
generation and NVIDIA-hosted models for engineering reasoning.

Production embedding model:

`@cf/baai/bge-small-en-v1.5`

The hosted embedding architecture avoids loading a local transformer
model and PyTorch runtime into the production application process.

Additional deployment optimizations include:

- Lightweight production dependencies.
- Bounded repository and index caching.
- Repository archive and source-size limits.
- Controlled source-code chunk generation.
- Streaming repository archive downloads.

These optimizations are intended to reduce memory consumption
in resource-constrained cloud environments.

## Research and Evaluation

Decimeth investigates engineering impact prediction through
hybrid retrieval, dependency modeling, static code analysis,
and evidence-grounded engineering reasoning.

### Evaluation Methodology

The controlled evaluation framework uses historical repository
snapshots and subsequent Git changes as approximate reference labels.

Engineering impact candidates are evaluated using:

- Precision@K
- Recall@K
- F1@K
- Reciprocal Rank
- Average Precision
- Normalized Discounted Cumulative Gain (nDCG)

### Preliminary Benchmark Results

Initial controlled experiments were conducted on two historical
cases involving Flask and Express.js.

| Method | Precision@10 | Recall@10 | F1@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| BM25 | 0.2000 | 0.2858 | 0.2352 | 0.2455 |
| Dense | 0.1000 | 0.1429 | 0.1177 | 0.0990 |
| Hybrid | 0.2000 | 0.2858 | 0.2352 | 0.1759 |
| **HEIR** | **0.2500** | **0.3572** | **0.2941** | **0.2661** |

### Ablation Study

The ablation study investigates the contribution of individual
components within the HEIR framework.

| Configuration | F1@10 | nDCG@10 |
|---|---:|---:|
| Full HEIR | 0.2941 | 0.2661 |
| Without Static Analysis | 0.2941 | 0.2540 |
| Without Dependency Analysis | 0.2941 | 0.2371 |
| Retrieval Only | 0.2352 | 0.1727 |
| Dependency Only | 0.1177 | 0.1399 |

The preliminary results suggest that incorporating dependency
relationships and static-analysis signals can improve ranking
quality within the evaluated cases.

These experiments are exploratory. The limited sample size does not
establish statistical significance or general superiority over
other approaches.

The recorded results represent the original controlled experimental
configuration, not a separate benchmark of the production
Cloudflare embedding configuration.

## Historical Dataset Generation

The research infrastructure generates candidate evaluation cases
from historical Git repository changes.

Each case contains:

- Repository URL.
- Base commit SHA.
- Target commit SHA.
- Engineering decision proxy.
- Reference source files.
- Reference label source.
- Manual review status.

Historical changes serve as approximate impact labels and require
manual review before formal research evaluation.

## Engineering Decision Reports

Decimeth generates structured engineering reports containing:

- Executive summary.
- Engineering decision interpretation.
- Repository statistics.
- Potentially impacted files.
- Engineering impact rankings.
- Dependency relationships.
- Implementation recommendations.
- Risk and regression assessment.
- Testing strategies.
- Implementation planning.
- Source evidence verification.
- Performance metrics.
- Assumptions and limitations.

Reports can be accessed through the application dashboard
and exported in PDF and Markdown formats.

## Project Structure

```text
Decimeth/
├── adapters/
├── auth/
├── core/
│   ├── decision_parser.py
│   ├── embedding_provider.py
│   ├── repository_retriever.py
│   ├── repository_cache.py
│   ├── hybrid_retriever.py
│   ├── code_analyzer.py
│   ├── repository_graph_builder.py
│   ├── impact_scope_resolver.py
│   ├── impact_ranker.py
│   ├── context_builder.py
│   ├── impact_analyzer.py
│   ├── evidence_verifier.py
│   └── llm_provider.py
├── database/
├── frontend/
├── integrations/
├── models/
├── research/
├── routes/
├── services/
├── tests/
├── app.py
├── config.py
├── pipeline.py
├── deploy.py
├── requirements.txt
├── requirements-render.txt
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12
- Node.js and npm
- Git
- NVIDIA API credentials
- GitHub OAuth credentials
- Cloudflare Workers AI credentials for hosted embeddings

### Backend Setup

Create a Python virtual environment.

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell.

```powershell
.\.venv\Scripts\Activate.ps1
```

Install backend dependencies.

```bash
pip install -r requirements.txt
```

Configure the required environment variables in a local `.env` file.

Start the backend server.

```bash
python app.py
```

Backend URL:

http://127.0.0.1:5000

### Frontend Setup

Open a separate terminal.

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:

http://127.0.0.1:5173

### Environment Configuration

Configure credentials and application settings for:

- NVIDIA API.
- GitHub API.
- GitHub OAuth.
- Flask and JWT authentication.
- Database connection.
- Selected embedding provider.
- Optional Slack integration.

Sensitive credentials must be stored in environment variables and
must never be committed to version control.

## Running Research Experiments

### Generate Historical Candidate Cases

```bash
python -m research.final_research expand --repo https://github.com/pallets/flask --repo https://github.com/expressjs/express --limit 5 --scan 150
```

### Audit Previously Saved Experiments

```bash
python -m research.final_research audit --k 10
```

### Run Controlled Evaluation

```bash
python -m research.controlled_evaluation --limit 2 --k 10
```

### Expanded Evaluation

```bash
python -m research.controlled_evaluation --limit 10 --k 10
```

Review candidate reference labels before using expanded experimental
results for formal research or publication.

## Deployment

Decimeth is deployed as a Python web service on Render using:

- Gunicorn as the production application server.
- Flask for REST API and application routing.
- Compiled React frontend assets.
- Cloudflare Workers AI for hosted embeddings.
- NVIDIA API for engineering reasoning.

The backend and compiled frontend are served from a single
deployed application.

Production-specific dependencies are maintained separately in
`requirements-render.txt`.

The production application entry point is `deploy.py`.

**Live URL:** https://decimeth.onrender.com

## Limitations

- Historical Git changes provide incomplete engineering impact labels.
- Commit descriptions may not fully represent engineering intent.
- AI-generated recommendations require human review.
- Current controlled evaluation results are preliminary.
- The current public analysis workflow supports public repositories.
- Repository size and indexing limits may restrict analysis coverage.
- Static analysis may not capture all runtime dependencies.
- External AI services are subject to availability and usage quotas.
- Free-tier hosting may introduce cold-start delays.
- SQLite storage on ephemeral hosting infrastructure is not durable.
- Large-scale performance and concurrent-user scalability require
  further validation.

## Future Work

- Large-scale multi-repository evaluation.
- Human-annotated engineering impact datasets.
- Runtime dependency and test execution analysis.
- Incremental repository indexing.
- Pull request impact intelligence.
- CI/CD integration.
- Persistent production database storage.
- Background job queue infrastructure.
- Microsoft Teams integration.
- Enterprise collaboration and access management.

## Author

**Mohan Vamsi Kanagala**

GitHub: https://github.com/MohanVamsi8526

## Project Status

Decimeth is a functional, deployed research prototype that demonstrates
the integration of retrieval-augmented generation, repository intelligence,
static analysis, dependency modeling, engineering impact prediction,
and evidence-grounded AI reasoning.

---

**Decimeth — Understand the impact before implementing the decision.**