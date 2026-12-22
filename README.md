# Decimeth

### Evidence-Grounded Engineering Decision Intelligence

Decimeth is an AI-powered engineering decision-support platform that analyzes
software repositories, predicts potentially impacted components, investigates
dependency relationships, verifies supporting evidence, and generates
actionable implementation reports.

## Problem Statement

Engineering teams often make architectural and implementation decisions
without a complete understanding of their impact across a codebase.

Decimeth addresses this challenge by combining repository-aware retrieval,
static analysis, dependency modeling, impact ranking, and AI-assisted
engineering reasoning.

## Key Features

- Secure user authentication
- GitHub repository integration
- Hybrid code retrieval using BM25 and FAISS
- Repository dependency graph construction
- HEIR-based engineering impact ranking
- Source evidence verification
- AI-generated implementation recommendations
- Risk assessment and testing strategies
- Interactive dependency visualization
- Engineering decision comparison
- PDF and Markdown report export
- Analysis history and report library
- Slack integration
- Historical dataset generation
- Controlled benchmark and ablation evaluation
- Research analytics dashboard

## System Architecture

```mermaid
flowchart TD
    A[React Web Application] --> C[Flask REST API]
    B[Slack Bot] --> C
    C --> D[Decision Parsing]
    D --> E[Repository Retrieval]
    E --> F[Hybrid BM25 and FAISS Search]
    E --> G[Static Code Analysis]
    G --> H[Dependency Graph]
    F --> I[HEIR Impact Ranking]
    H --> I
    I --> J[AI Engineering Reasoning]
    J --> K[Evidence Verification]
    K --> L[Engineering Decision Report]
    L --> M[Web Dashboard and PDF Export]
    L --> N[Slack Response]
```

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, Framer Motion |
| Backend | Python, Flask |
| Authentication | JWT, GitHub OAuth |
| Database | SQLite |
| Semantic Retrieval | FAISS, Local Embeddings |
| Keyword Retrieval | BM25 |
| Dependency Analysis | NetworkX |
| AI Inference | NVIDIA API |
| Graph Visualization | React Flow |
| Collaboration | Slack |
| Report Export | jsPDF, Markdown |

## Research Contributions

Decimeth investigates a hybrid approach to engineering impact prediction
by combining:

1. Semantic and keyword-based code retrieval.
2. Repository dependency relationships.
3. Static code-analysis signals.
4. Evidence-grounded engineering recommendations.

The HEIR framework ranks potentially affected repository components
using retrieval relevance, dependency relevance and static complexity signals.

## Preliminary Controlled Evaluation

The controlled evaluation uses historical repository snapshots and
subsequent Git changes as reference labels.

Initial experiments were conducted on two cases across Flask and Express.js.

| Method | Precision@10 | Recall@10 | F1@10 | nDCG@10 |
|---|---:|---:|---:|---:|
| BM25 | 0.2000 | 0.2858 | 0.2352 | 0.2455 |
| Dense | 0.1000 | 0.1429 | 0.1177 | 0.0990 |
| Hybrid | 0.2000 | 0.2858 | 0.2352 | 0.1759 |
| HEIR | 0.2500 | 0.3572 | 0.2941 | 0.2661 |

### Ablation Study

| Configuration | F1@10 | nDCG@10 |
|---|---:|---:|
| Full HEIR | 0.2941 | 0.2661 |
| Without Static | 0.2941 | 0.2540 |
| Without Dependency | 0.2941 | 0.2371 |
| Retrieval Only | 0.2352 | 0.1727 |
| Dependency Only | 0.1177 | 0.1399 |

These are preliminary exploratory results.
The limited sample size does not establish statistical significance
or general superiority over competing methods.

## Installation

### Backend

Create and activate a Python virtual environment, install the required
dependencies, and configure the environment variables.

```bash
pip install -r requirements.txt
python app.py
```

Backend server:

http://127.0.0.1:5000

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend application:

http://127.0.0.1:5173

### Configuration

Configure the required NVIDIA, GitHub OAuth, JWT and optional Slack
credentials in the local environment file.

Never commit real API keys, access tokens or application secrets.

## Research Experiments

### Generate historical candidate cases

```bash
python -m research.final_research expand --repo https://github.com/pallets/flask --repo https://github.com/expressjs/express --limit 5 --scan 150
```

### Audit previously saved experiments

```bash
python -m research.final_research audit --k 10
```

### Run controlled evaluation

```bash
python -m research.controlled_evaluation --limit 2 --k 10
```

### Expanded evaluation

```bash
python -m research.controlled_evaluation --limit 10 --k 10
```

Review candidate labels before using expanded results for publication.

Controlled experimental results are saved separately from earlier pilot
experiments and displayed through the Research Analytics dashboard.

## Limitations

- Historical Git changes provide incomplete proxy labels for engineering impact.
- Commit descriptions may not fully represent the original engineering decision.
- AI-generated recommendations and effort estimates require human review.
- Current evaluation results are preliminary.
- Private repository analysis is not enabled in the current frontend.
- Microsoft Teams integration remains future work.
- Production scalability and broader empirical effectiveness require validation.

## Future Work

- Large-scale multi-repository evaluation.
- Human-annotated engineering impact datasets.
- Runtime dependency and test execution analysis.
- Pull request and CI/CD integration.
- Enterprise collaboration and access management.

## Project Status

Functional academic research prototype with full-stack application,
engineering decision analysis, collaboration integration and controlled
evaluation infrastructure.