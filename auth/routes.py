
from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
    set_access_cookies,
    unset_jwt_cookies
)

from email_validator import (
    validate_email,
    EmailNotValidError
)

from sqlalchemy.exc import IntegrityError

from database.extensions import db
from database.models import User

from auth.security import (
    hash_password,
    verify_password
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


@auth_bp.post("/register")
def register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Invalid request body"
        }), 400

    name = data.get("name", "")
    email = data.get("email", "")
    password = data.get("password", "")

    if not all(
        isinstance(value, str)
        for value in (name, email, password)
    ):
        return jsonify({
            "error": "Invalid input"
        }), 400

    name = name.strip()
    email = email.strip()

    if not 2 <= len(name) <= 120:
        return jsonify({
            "error": "Enter a valid name"
        }), 400

    try:
        email = validate_email(
            email,
            check_deliverability=False
        ).normalized.lower()

    except EmailNotValidError:

        return jsonify({
            "error": "Invalid email address"
        }), 400

    if not 8 <= len(password) <= 128:

        return jsonify({
            "error": (
                "Password must contain "
                "8 to 128 characters"
            )
        }), 400

    existing_user = User.query.filter_by(
        email=email
    ).first()

    if existing_user:

        return jsonify({
            "error": "Unable to register with this email"
        }), 409

    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        auth_provider="email"
    )

    try:

        db.session.add(user)
        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        return jsonify({
            "error": "Unable to register with this email"
        }), 409

    access_token = create_access_token(
        identity=user.id
    )

    response = jsonify({
        "message": "Registration successful",
        "user": user.to_dict()
    })

    set_access_cookies(
        response,
        access_token
    )

    return response, 201


@auth_bp.post("/login")
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Invalid request body"
        }), 400

    email = data.get("email", "")
    password = data.get("password", "")

    if not isinstance(email, str) or not isinstance(
        password, str
    ):
        return jsonify({
            "error": "Invalid credentials"
        }), 401

    if len(email) > 255 or len(password) > 128:
        return jsonify({
            "error": "Invalid credentials"
        }), 401

    email = email.strip().lower()

    user = User.query.filter_by(
        email=email
    ).first()

    if not user or not verify_password(
        password,
        user.password_hash
    ):

        return jsonify({
            "error": "Invalid email or password"
        }), 401

    access_token = create_access_token(
        identity=user.id
    )

    response = jsonify({
        "message": "Login successful",
        "user": user.to_dict()
    })

    set_access_cookies(
        response,
        access_token
    )

    return response, 200


@auth_bp.get("/me")
@jwt_required()
def current_user():

    user_id = get_jwt_identity()

    user = db.session.get(
        User,
        user_id
    )

    if not user:

        return jsonify({
            "error": "User not found"
        }), 404

    return jsonify({
        "user": user.to_dict()
    }), 200


@auth_bp.post("/logout")
@jwt_required()
def logout():

    response = jsonify({
        "message": "Logout successful"
    })

    unset_jwt_cookies(response)

    return response, 200
