
import os
import time
import hmac
import json

from pathlib import Path
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv

load_dotenv()

from flask import (
    Flask,
    request,
    jsonify,
    Response
)

from flask_jwt_extended import (
    jwt_required,
    verify_jwt_in_request,
    get_jwt_identity
)

from database.extensions import db, migrate, jwt
from database.models import User, Analysis
from auth.routes import auth_bp
from integrations.github import github_bp
from routes.repositories import repositories_bp

from pipeline import DecimethPipeline
from core.repository_cache import RepositoryCache
from services.report_formatter import ReportFormatter


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent

app.config.update(
    SECRET_KEY=os.environ["SECRET_KEY"],

    SQLALCHEMY_DATABASE_URI=os.getenv(
        "DATABASE_URL",
        "sqlite:///decimeth.db"
    ),

    SQLALCHEMY_TRACK_MODIFICATIONS=False,

    JWT_SECRET_KEY=os.environ["JWT_SECRET_KEY"],

    JWT_TOKEN_LOCATION=["cookies"],

    JWT_ACCESS_TOKEN_EXPIRES=timedelta(hours=8),

    JWT_COOKIE_SECURE=(
        os.getenv("COOKIE_SECURE", "false").lower()
        == "true"
    ),

    JWT_COOKIE_SAMESITE="Lax",

    JWT_COOKIE_CSRF_PROTECT=True,

    SESSION_COOKIE_HTTPONLY=True,

    SESSION_COOKIE_SAMESITE="Lax",

    SESSION_COOKIE_SECURE=(
        os.getenv("COOKIE_SECURE", "false").lower()
        == "true"
    ),

    MAX_CONTENT_LENGTH=1024 * 1024
)


# ==========================================
# DATABASE AND AUTHENTICATION
# ==========================================

db.init_app(app)
migrate.init_app(app, db)
jwt.init_app(app)

app.register_blueprint(auth_bp)
app.register_blueprint(github_bp)
app.register_blueprint(repositories_bp)

executor = ThreadPoolExecutor(max_workers=1)


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

with app.app_context():

    db.create_all()

    # Internal service account for Slack
    slack_user = User.query.filter_by(
        auth_provider="slack_service"
    ).first()

    if slack_user is None:

        slack_user = User(
            name="Decimeth Slack Service",
            auth_provider="slack_service"
        )

        db.session.add(slack_user)

    # Recover unfinished jobs after restart
    unfinished_jobs = Analysis.query.filter(
        Analysis.status.in_(
            ["queued", "processing", "pending"]
        )
    ).all()

    for job in unfinished_jobs:

        job.status = "failed"

        job.error = (
            "Analysis interrupted by server restart"
        )

        job.completed_at = datetime.now(
            timezone.utc
        )

    db.session.commit()


# ==========================================
# AUTHORIZATION HELPERS
# ==========================================

def get_request_user():

    supplied_key = request.headers.get(
        "X-Decimeth-Service-Key", ""
    )

    expected_key = os.getenv(
        "SLACK_SERVICE_KEY", ""
    )

    if supplied_key:

        if not expected_key or not hmac.compare_digest(
            supplied_key.encode(),
            expected_key.encode()
        ):
            return None

        return User.query.filter_by(
            auth_provider="slack_service"
        ).first()

    verify_jwt_in_request()

    return db.session.get(
        User,
        get_jwt_identity()
    )


def get_owned_analysis(job_id, user_id):

    return Analysis.query.filter_by(
        id=job_id,
        user_id=user_id
    ).first()


# ==========================================
# BACKGROUND ANALYSIS ENGINE
# ==========================================

def process_analysis(job_id, repo_url, decision):

    start_time = time.perf_counter()

    with app.app_context():

        try:

            job = db.session.get(
                Analysis,
                job_id
            )

            if job is None:
                return

            job.status = "processing"

            db.session.commit()

            pipeline = DecimethPipeline()

            result = pipeline.run(
                repo_url,
                decision
            )

            elapsed = round(
                time.perf_counter() - start_time,
                2
            )

            job = db.session.get(
                Analysis,
                job_id
            )

            diagnostics = result.get(
                "research_analysis", {}
            ).get(
                "retrieval_diagnostics", []
            )

            if diagnostics:

                job.commit_sha = diagnostics[0].get(
                    "commit_sha"
                )

            job.status = "completed"

            job.result = result

            job.execution_time_seconds = elapsed

            job.completed_at = datetime.now(
                timezone.utc
            )

            db.session.commit()

        except Exception:

            db.session.rollback()

            app.logger.exception(
                "Analysis failed: %s",
                job_id
            )

            job = db.session.get(
                Analysis,
                job_id
            )

            if job is not None:

                job.status = "failed"

                job.error = (
                    "Engineering analysis failed. "
                    "Check server logs."
                )

                job.execution_time_seconds = round(
                    time.perf_counter() - start_time,
                    2
                )

                job.completed_at = datetime.now(
                    timezone.utc
                )

                db.session.commit()


# ==========================================
# SYSTEM ENDPOINTS
# ==========================================

@app.get("/")
def home():

    return jsonify({
        "application": "Decimeth",
        "description": (
            "AI-powered Engineering Decision "
            "Intelligence System"
        ),
        "version": "2.0.0",
        "status": "running",
        "framework": "Flask"
    })


@app.get("/health")
def health():

    return jsonify({
        "status": "healthy",
        "service": "Decimeth API",
        "version": "2.0.0"
    })


# ==========================================
# SUBMIT ENGINEERING DECISION
# ==========================================

@app.post("/api/analyze")
def analyze():

    user = get_request_user()

    if user is None:

        return jsonify({
            "error": "Unauthorized"
        }), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "error": "JSON request body is required"
        }), 400

    repo_url = data.get("repository")

    decision = data.get("decision")

    if not isinstance(repo_url, str) or not repo_url.strip():

        return jsonify({
            "error": "Repository URL is required"
        }), 400

    if not isinstance(decision, str):

        return jsonify({
            "error": "Engineering decision is required"
        }), 400

    decision = decision.strip()

    if not 10 <= len(decision) <= 10000:

        return jsonify({
            "error": (
                "Decision must contain "
                "10 to 10000 characters"
            )
        }), 400

    try:

        repo_url = RepositoryCache.normalize_url(
            repo_url.strip()
        )

    except (ValueError, TypeError):

        return jsonify({
            "error": "Invalid GitHub repository URL"
        }), 400

    # Verify public repositories with the configured GitHub token.
    # The server token must have no access to private repositories.
    import requests
    import re

    repo_path = repo_url.removeprefix(
        "https://github.com/"
    ).rstrip("/").removesuffix(".git")

    if (
        not repo_url.startswith("https://github.com/")
        or not re.fullmatch(
            r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+",
            repo_path
        )
        or repo_path.rsplit("/", 1)[-1] in {".", ".."}
    ):
        return jsonify({
            "error": "Invalid GitHub repository URL"
        }), 400

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Decimeth"
    }

    github_token = os.getenv("GITHUB_TOKEN", "").strip()

    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"
    else:
        app.logger.warning(
            "GITHUB_TOKEN is not configured; "
            "using unauthenticated GitHub verification"
        )

    try:
        repository_response = requests.get(
            f"https://api.github.com/repos/{repo_path}",
            headers=headers,
            timeout=20
        )

        status = repository_response.status_code

        if status != 200:
            app.logger.warning(
                "GitHub repository verification failed: "
                "HTTP %s, rate limit remaining=%s",
                status,
                repository_response.headers.get(
                    "X-RateLimit-Remaining", "unknown"
                )
            )

        if status == 401:
            return jsonify({
                "error": "GitHub authentication failed. "
                         "Contact the administrator."
            }), 502

        if status in (403, 429):
            return jsonify({
                "error": "GitHub API access restricted or "
                         "rate limited. Please try again later."
            }), 503

        if status == 404:
            return jsonify({
                "error": "Repository not found or inaccessible. "
                         "Only public repositories are supported."
            }), 404

        if status != 200:
            return jsonify({
                "error": "GitHub repository verification failed."
            }), 502

        repository_data = repository_response.json()

        if not isinstance(repository_data, dict):
            return jsonify({
                "error": "Unexpected GitHub verification response."
            }), 502

        if (
            repository_data.get("private") is not False
            or repository_data.get(
                "visibility", "public"
            ) != "public"
        ):
            return jsonify({
                "error": "Private repository analysis is not enabled"
            }), 403

    except (requests.RequestException, ValueError):
        app.logger.warning(
            "GitHub repository verification request failed"
        )
        return jsonify({
            "error": "Unable to verify GitHub repository"
        }), 502

    active_jobs = Analysis.query.filter(
        Analysis.user_id == user.id,
        Analysis.status.in_(
            ["queued", "processing"]
        )
    ).count()

    if active_jobs >= 2:

        return jsonify({
            "error": (
                "Please wait for existing "
                "analyses to finish"
            )
        }), 429

    job = Analysis(
        user_id=user.id,
        repository=repo_url,
        decision=decision,
        status="queued"
    )

    db.session.add(job)

    db.session.commit()

    job_id = job.id

    executor.submit(
        process_analysis,
        job_id,
        repo_url,
        decision
    )

    return jsonify({
        "message": "Engineering analysis submitted",
        "job_id": job_id,
        "status": "queued",
        "status_url": f"/api/status/{job_id}"
    }), 202


# ==========================================
# ANALYSIS STATUS
# ==========================================

@app.get("/api/status/<job_id>")
def get_status(job_id):

    user = get_request_user()

    if user is None:

        return jsonify({
            "error": "Unauthorized"
        }), 401

    job = get_owned_analysis(
        job_id,
        user.id
    )

    if job is None:

        return jsonify({
            "error": "Analysis job not found"
        }), 404

    result = job.to_dict(
        include_result=True
    )

    result["job_id"] = job.id

    return jsonify(result)


# ==========================================
# ANALYSIS HISTORY
# ==========================================

@app.get("/api/history")
@jwt_required()
def analysis_history():

    user_id = get_jwt_identity()

    page = max(
        request.args.get("page", 1, type=int),
        1
    )

    pagination = Analysis.query.filter_by(
        user_id=user_id
    ).order_by(
        Analysis.created_at.desc()
    ).paginate(
        page=page,
        per_page=20,
        error_out=False
    )

    return jsonify({
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
        "analyses": [
            job.to_dict()
            for job in pagination.items
        ]
    })


# ==========================================
# INDIVIDUAL ENGINEERING REPORT
# ==========================================

@app.get("/api/reports/<job_id>")
@jwt_required()
def get_report(job_id):

    job = get_owned_analysis(
        job_id,
        get_jwt_identity()
    )

    if job is None:

        return jsonify({
            "error": "Report not found"
        }), 404

    if job.status != "completed":

        return jsonify({
            "error": "Report is not ready",
            "status": job.status
        }), 409

    return jsonify(
        job.to_dict(include_result=True)
    )


# ==========================================
# DOWNLOAD MARKDOWN REPORT
# ==========================================

@app.get("/api/reports/<job_id>/download")
@jwt_required()
def download_report(job_id):

    job = get_owned_analysis(
        job_id,
        get_jwt_identity()
    )

    if job is None:

        return jsonify({
            "error": "Report not found"
        }), 404

    if job.status != "completed" or not job.result:

        return jsonify({
            "error": "Report is not ready"
        }), 409

    markdown = ReportFormatter.to_markdown(
        job.result
    )

    return Response(
        markdown,
        mimetype="text/markdown",
        headers={
            "Content-Disposition": (
                "attachment; filename="
                f"decimeth-report-{job_id}.md"
            )
        }
    )


# ==========================================
# DELETE ANALYSIS
# ==========================================

@app.delete("/api/history/<job_id>")
@jwt_required()
def delete_analysis(job_id):

    job = get_owned_analysis(
        job_id,
        get_jwt_identity()
    )

    if job is None:

        return jsonify({
            "error": "Analysis not found"
        }), 404

    if job.status in ["queued", "processing"]:

        return jsonify({
            "error": "Analysis is still running"
        }), 409

    db.session.delete(job)

    db.session.commit()

    return jsonify({
        "message": "Analysis deleted successfully"
    })


# ==========================================
# DASHBOARD STATISTICS
# ==========================================

@app.get("/api/dashboard")
@jwt_required()
def dashboard():

    user_id = get_jwt_identity()

    query = Analysis.query.filter_by(
        user_id=user_id
    )

    total = query.count()

    completed = query.filter_by(
        status="completed"
    ).count()

    failed = query.filter_by(
        status="failed"
    ).count()

    processing = query.filter(
        Analysis.status.in_(
            ["queued", "processing"]
        )
    ).count()

    repositories = db.session.query(
        Analysis.repository
    ).filter_by(
        user_id=user_id
    ).distinct().count()

    recent = query.order_by(
        Analysis.created_at.desc()
    ).limit(5).all()

    return jsonify({
        "statistics": {
            "total_analyses": total,
            "completed_analyses": completed,
            "failed_analyses": failed,
            "active_analyses": processing,
            "repositories_analyzed": repositories
        },
        "recent_analyses": [
            job.to_dict()
            for job in recent
        ]
    })


# ==========================================
# RESEARCH RESULTS API
# ==========================================

@app.get("/api/research/results")
@jwt_required()
def research_results():

    results_path = (
        BASE_DIR
        / "research"
        / "results"
        / "combined_research_results.json"
    )

    if not results_path.exists():

        return jsonify({
            "error": "Research results not available"
        }), 404

    with results_path.open(
        "r",
        encoding="utf-8"
    ) as file:

        data = json.load(file)

    # Expose aggregate research metrics only.
    # Avoid leaking repository-specific case data.
    benchmark = data.get("benchmark", {})

    ablation = data.get("ablation", {})

    return jsonify({
        "framework": data.get("framework"),
        "methodology": data.get("methodology"),
        "research_stage": data.get("research_stage"),
        "generated_at": data.get("generated_at"),
        "benchmark": {
            "experiment_status": benchmark.get(
                "experiment_status"
            ),
            "dataset_statistics": benchmark.get(
                "dataset_statistics"
            ),
            "summary": benchmark.get("summary"),
            "limitations": benchmark.get(
                "limitations"
            )
        },
        "ablation": {
            "experiment_status": ablation.get(
                "experiment_status"
            ),
            "summary": ablation.get("summary"),
            "component_effects": ablation.get(
                "component_effects"
            ),
            "limitations": ablation.get(
                "limitations"
            )
        }
    })


# ==========================================
# START SERVER
# ==========================================

if __name__ == "__main__":

    print("=" * 55)
    print("DECIMETH ENGINEERING INTELLIGENCE API")
    print("Version: 2.0.0")
    print("Database: Connected")
    print("Authentication: Enabled")
    print("Persistent Analysis History: Enabled")
    print("Research API: Enabled")
    print("Server: http://127.0.0.1:5000")
    print("=" * 55)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
