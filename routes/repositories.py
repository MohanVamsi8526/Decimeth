
import requests

from flask import Blueprint, jsonify, request

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from cryptography.fernet import InvalidToken

from database.extensions import db
from database.models import User
from auth.security import decrypt_token


repositories_bp = Blueprint(
    "repositories",
    __name__,
    url_prefix="/api/repositories"
)


@repositories_bp.get("")
@jwt_required()
def get_repositories():

    user = db.session.get(
        User,
        get_jwt_identity()
    )

    if not user:

        return jsonify({
            "error": "User not found"
        }), 404

    if not user.github_token_encrypted:

        return jsonify({
            "error": "Sign in with GitHub first",
            "github_connected": False,
            "login_url": "/api/auth/github/login"
        }), 403

    try:

        token = decrypt_token(
            user.github_token_encrypted
        )

    except InvalidToken:

        return jsonify({
            "error": "GitHub authorization is invalid. Sign in again."
        }), 401

    page = max(
        request.args.get("page", 1, type=int),
        1
    )

    try:

        response = requests.get(
            "https://api.github.com/user/repos",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json"
            },
            params={
                "visibility": "public",
                "affiliation": "owner",
                "sort": "updated",
                "direction": "desc",
                "per_page": 100,
                "page": page
            },
            timeout=20
        )

        if response.status_code == 401:

            user.github_token_encrypted = None

            db.session.commit()

            return jsonify({
                "error": "GitHub session expired. Sign in again.",
                "github_connected": False,
                "login_url": "/api/auth/github/login"
            }), 401

        response.raise_for_status()

        repositories = response.json()

    except (requests.RequestException, ValueError):

        return jsonify({
            "error": "Unable to fetch GitHub repositories"
        }), 502

    results = []

    for repo in repositories:

        if repo.get("private"):
            continue

        results.append({
            "id": repo["id"],
            "name": repo["name"],
            "full_name": repo["full_name"],
            "description": repo.get("description"),
            "url": repo["html_url"],
            "language": repo.get("language"),
            "default_branch": repo.get("default_branch"),
            "private": False,
            "stars": repo.get("stargazers_count", 0),
            "forks": repo.get("forks_count", 0),
            "updated_at": repo.get("updated_at"),
            "owner": repo.get("owner", {}).get("login")
        })

    return jsonify({
        "github_username": user.github_username,
        "github_connected": True,
        "page": page,
        "has_next_page": "next" in response.links,
        "total_on_page": len(results),
        "repositories": results
    })
