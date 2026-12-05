from flask import Blueprint, jsonify

api_bp = Blueprint("api", __name__, url_prefix="/api")


# Keep a lightweight health check route on api_bp to verify blueprint registration before adding product CRUD routes.
@api_bp.get("/ping")
def ping():
    return "pong"


@api_bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200