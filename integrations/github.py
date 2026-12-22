import os
import time
import secrets
import hmac
import requests

from urllib.parse import urlencode

from flask import (
    Blueprint,
    redirect,
    request,
    jsonify,
    session
)

from flask_jwt_extended import (
    create_access_token,
    set_access_cookies
)

from sqlalchemy.exc import IntegrityError

from database.extensions import db
from database.models import User
from auth.security import encrypt_token


github_bp = Blueprint(
    "github",
    __name__,
    url_prefix="/api/auth/github"
)


@github_bp.get("/login")
def github_login():

    state = secrets.token_urlsafe(32)

    session["github_oauth_state"] = state
    session["github_oauth_started"] = time.time()

    params = {

        "client_id": os.environ["GITHUB_CLIENT_ID"],

        "redirect_uri": os.environ["GITHUB_REDIRECT_URI"],

        "scope": "read:user",

        "state": state

    }

    return redirect(

        "https://github.com/login/oauth/authorize?"

        + urlencode(params)

    )


@github_bp.get("/callback")
def github_callback():

    code = request.args.get("code")

    state = request.args.get("state", "")


    expected_state = session.pop(

        "github_oauth_state", ""

    )


    started = session.pop(

        "github_oauth_started", 0

    )


    if (

        not code

        or not expected_state

        or not hmac.compare_digest(

            state, expected_state

        )

        or time.time() - started > 600

    ):

        return jsonify({

            "error": "Invalid or expired GitHub authorization"

        }), 400


    try:

        token_response = requests.post(

            "https://github.com/login/oauth/access_token",

            data={

                "client_id": os.environ[

                    "GITHUB_CLIENT_ID"

                ],

                "client_secret": os.environ[

                    "GITHUB_CLIENT_SECRET"

                ],

                "code": code,

                "redirect_uri": os.environ[

                    "GITHUB_REDIRECT_URI"

                ]

            },

            headers={

                "Accept": "application/json"

            },

            timeout=20

        )


        token_response.raise_for_status()

        token_data = token_response.json()


        access_token = token_data.get(

            "access_token"

        )


        if not access_token:

            return jsonify({

                "error": "GitHub authorization failed"

            }), 400


        profile_response = requests.get(

            "https://api.github.com/user",

            headers={

                "Authorization": f"Bearer {access_token}",

                "Accept": "application/vnd.github+json"

            },

            timeout=20

        )


        profile_response.raise_for_status()

        profile = profile_response.json()


    except (requests.RequestException, ValueError):

        return jsonify({

            "error": "GitHub API request failed"

        }), 502


    github_id = str(profile["id"])


    user = User.query.filter_by(

        github_id=github_id

    ).first()


    if user is None:

        user = User(

            name=profile.get("name") or profile["login"],

            github_id=github_id,

            github_username=profile["login"],

            auth_provider="github"

        )

        db.session.add(user)


    user.github_username = profile["login"]

    user.avatar_url = profile.get("avatar_url")

    user.github_token_encrypted = encrypt_token(

        access_token

    )


    try:

        db.session.commit()


    except IntegrityError:

        db.session.rollback()

        return jsonify({

            "error": "Unable to save GitHub account"

        }), 409


    jwt_token = create_access_token(

        identity=user.id

    )


    # Redirect to React after successful authentication.

    frontend_url = os.environ.get(

        "FRONTEND_URL",

        "http://127.0.0.1:5173"

    ).rstrip("/")


    response = redirect(

        f"{frontend_url}/dashboard"

    )


    # Preserve the authenticated JWT cookie.

    set_access_cookies(

        response,

        jwt_token

    )


    return response