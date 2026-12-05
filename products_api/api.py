from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash

from .extensions import db
from .models import User

api_bp = Blueprint("api", __name__, url_prefix="/api")

# Keep a lightweight health check route on api_bp to verify blueprint registration
# before adding product CRUD routes.
@api_bp.get("/ping")
def ping():
    return "pong"


@api_bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@api_bp.post("/register")
def register():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Invalid email or password does not meet requirements.",
        }), 400

    raw_email = payload.get("email")
    raw_password = payload.get("password")

    if not isinstance(raw_email, str) or not isinstance(raw_password, str):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Invalid email or password does not meet requirements.",
        }), 400

    email = raw_email.strip().lower()
    if (
        not email
        or len(email) > 255
        or "@" not in email
        or "." not in email.split("@")[-1]
    ):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Invalid email or password does not meet requirements.",
        }), 400

    if not (8 <= len(raw_password) <= 128):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Invalid email or password does not meet requirements.",
        }), 400

    existing_user = User.query.filter_by(email=email).first()
    if existing_user is not None:
        return jsonify({
            "code": "EMAIL_TAKEN",
            "message": "An account with that email already exists.",
        }), 409

    password_hash = generate_password_hash(raw_password)
    user = User(email=email, password_hash=password_hash)
    db.session.add(user)
    db.session.commit()

    created_at_iso = (
        user.created_at.isoformat() + "Z"
        if user.created_at is not None and user.created_at.tzinfo is None
        else (user.created_at.isoformat() if user.created_at is not None else None)
    )

    return jsonify({
        "code": "USER_CREATED",
        "user": {
            "id": user.id,
            "email": user.email,
            "created_at": created_at_iso,
        },
    }), 201
