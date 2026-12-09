from datetime import datetime, timedelta

from functools import wraps

from flask import Blueprint, current_app, g, jsonify, request
import jwt
from werkzeug.security import generate_password_hash

from .extensions import db
from .models import Product, User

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


@api_bp.post("/login")
def login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "invalid credentials"}), 401

    raw_email = payload.get("email")
    raw_password = payload.get("password")

    if not isinstance(raw_email, str) or not isinstance(raw_password, str):
        return jsonify({"error": "invalid credentials"}), 401

    email = raw_email.strip().lower()
    if not email or not raw_password:
        return jsonify({"error": "invalid credentials"}), 401

    user = User.query.filter_by(email=email).first()
    if user is None or not user.verify_password(raw_password):
        return jsonify({"error": "invalid credentials"}), 401

    secret = current_app.config["JWT_SECRET_KEY"]
    expires_seconds = current_app.config["JWT_ACCESS_TOKEN_EXPIRES_SECONDS"]
    expires_at = datetime.utcnow() + timedelta(seconds=expires_seconds)
    claims = {
        "sub": str(user.id),
        "role": "user",
        "exp": expires_at,
    }
    token = jwt.encode(claims, secret, algorithm="HS256")
    if isinstance(token, bytes):
        token = token.decode("utf-8")

    return jsonify({"access_token": token}), 200


def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()
        if len(parts) != 2 or parts[0] != "Bearer" or not parts[1].strip():
            return jsonify({"error": "unauthorized"}), 401

        token = parts[1].strip()
        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
            )
            user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "token_expired"}), 401
        except (jwt.PyJWTError, KeyError, TypeError, ValueError):
            return jsonify({"error": "invalid_token"}), 401

        g.current_user_id = user_id
        return fn(*args, **kwargs)

    return wrapper


@api_bp.get("/me")
@jwt_required
def me():
    user = User.query.get(g.current_user_id)
    if user is None:
        return jsonify({"error": "unauthorized"}), 401
    return jsonify({
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
    }), 200


@api_bp.patch("/me")
@jwt_required
def update_me():
    user = User.query.get(g.current_user_id)
    if user is None:
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "invalid_json"}), 400

    if "display_name" in data:
        display_name = data["display_name"]
        if display_name is not None and not isinstance(display_name, str):
            return jsonify({"error": "invalid_display_name"}), 400
        user.display_name = display_name.strip() if isinstance(display_name, str) else None
        db.session.commit()

    return jsonify({
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
    }), 200

@api_bp.get("/admin/ping")
@jwt_required  # Token is verified here (returns 401 if missing, invalid, or expired)
def admin_ping():
    user = User.query.get(g.current_user_id)
    if user is None:
        return jsonify({"error": "unauthorized"}), 401
    if user.role != "admin":  # Role is checked here (returns 403 if authenticated user is not an admin)
        return jsonify({"error": "forbidden"}), 403
    return jsonify({"ok": True, "role": user.role}), 200


@api_bp.post("/products")
@jwt_required
def create_product():
    user = User.query.get(g.current_user_id)
    if user is None:
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "invalid_json"}), 400

    if "user_id" in data:
        return jsonify({"error": "user_id_not_allowed"}), 400

    raw_name = data.get("name")
    if not isinstance(raw_name, str) or not raw_name.strip():
        return jsonify({"error": "invalid_name"}), 400
    name = raw_name.strip()

    price_cents = data.get("price_cents")
    if isinstance(price_cents, bool) or not isinstance(price_cents, int) or price_cents < 0:
        return jsonify({"error": "invalid_price_cents"}), 400

    raw_sku = data.get("sku")
    if not isinstance(raw_sku, str) or not raw_sku.strip():
        return jsonify({"error": "invalid_sku"}), 400
    sku = raw_sku.strip()

    if Product.query.filter_by(sku=sku).first() is not None:
        return jsonify({"error": "sku_taken"}), 409

    description = data.get("description")
    if description is not None and not isinstance(description, str):
        return jsonify({"error": "invalid_description"}), 400

    status = data.get("status", "draft")
    if not isinstance(status, str) or not status.strip():
        return jsonify({"error": "invalid_status"}), 400
    status = status.strip()

    stock_quantity = data.get("stock_quantity", 0)
    if isinstance(stock_quantity, bool) or not isinstance(stock_quantity, int) or stock_quantity < 0:
        return jsonify({"error": "invalid_stock_quantity"}), 400

    product = Product(
        name=name,
        description=description,
        price_cents=price_cents,
        sku=sku,
        status=status,
        stock_quantity=stock_quantity,
        user_id=g.current_user_id,
    )
    db.session.add(product)
    db.session.commit()

    created_at_iso = (
        product.created_at.isoformat() + "Z"
        if product.created_at is not None and product.created_at.tzinfo is None
        else (product.created_at.isoformat() if product.created_at is not None else None)
    )

    return jsonify({
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "price_cents": product.price_cents,
        "sku": product.sku,
        "status": product.status,
        "stock_quantity": product.stock_quantity,
        "user_id": product.user_id,
        "created_at": created_at_iso,
    }), 201


@api_bp.get("/products")
@jwt_required
def list_products():
    products = Product.query.filter_by(user_id=g.current_user_id).all()
    items = []
    for product in products:
        created_at_iso = (
            product.created_at.isoformat() + "Z"
            if product.created_at is not None and product.created_at.tzinfo is None
            else (product.created_at.isoformat() if product.created_at is not None else None)
        )
        items.append({
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "price_cents": product.price_cents,
            "sku": product.sku,
            "status": product.status,
            "stock_quantity": product.stock_quantity,
            "user_id": product.user_id,
            "created_at": created_at_iso,
        })
    return jsonify(items), 200


@api_bp.get("/products/<int:product_id>")
@jwt_required
def get_product(product_id: int):
    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "not_found"}), 404

    created_at_iso = (
        product.created_at.isoformat() + "Z"
        if product.created_at is not None and product.created_at.tzinfo is None
        else (product.created_at.isoformat() if product.created_at is not None else None)
    )

    return jsonify({
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "price_cents": product.price_cents,
        "sku": product.sku,
        "status": product.status,
        "stock_quantity": product.stock_quantity,
        "user_id": product.user_id,
        "created_at": created_at_iso,
    }), 200


@api_bp.patch("/products/<int:product_id>")
@jwt_required
def update_product(product_id: int):
    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "not_found"}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "validation_error", "message": "Request body must be a non-empty JSON object"}), 400

    allowed_fields = {"name", "description", "price_cents", "sku", "status", "stock_quantity"}
    unknown_fields = set(data.keys()) - allowed_fields
    if unknown_fields:
        return jsonify({"error": "validation_error", "message": f"Unknown fields: {sorted(unknown_fields)}"}), 400

    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return jsonify({"error": "validation_error", "message": "name must be a non-empty string"}), 400
        product.name = data["name"].strip()

    if "description" in data:
        if data["description"] is not None and not isinstance(data["description"], str):
            return jsonify({"error": "validation_error", "message": "description must be a string or null"}), 400
        product.description = data["description"]

    if "price_cents" in data:
        if isinstance(data["price_cents"], bool) or not isinstance(data["price_cents"], int) or data["price_cents"] < 0:
            return jsonify({"error": "validation_error", "message": "price_cents must be a non-negative integer"}), 400
        product.price_cents = data["price_cents"]

    if "sku" in data:
        if not isinstance(data["sku"], str) or not data["sku"].strip():
            return jsonify({"error": "validation_error", "message": "sku must be a non-empty string"}), 400
        product.sku = data["sku"].strip()

    if "status" in data:
        if not isinstance(data["status"], str) or not data["status"].strip():
            return jsonify({"error": "validation_error", "message": "status must be a non-empty string"}), 400
        product.status = data["status"].strip()

    if "stock_quantity" in data:
        if isinstance(data["stock_quantity"], bool) or not isinstance(data["stock_quantity"], int) or data["stock_quantity"] < 0:
            return jsonify({"error": "validation_error", "message": "stock_quantity must be a non-negative integer"}), 400
        product.stock_quantity = data["stock_quantity"]

    db.session.commit()

    created_at_iso = (
        product.created_at.isoformat() + "Z"
        if product.created_at is not None and product.created_at.tzinfo is None
        else (product.created_at.isoformat() if product.created_at is not None else None)
    )

    return jsonify({
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "price_cents": product.price_cents,
        "sku": product.sku,
        "status": product.status,
        "stock_quantity": product.stock_quantity,
        "user_id": product.user_id,
        "created_at": created_at_iso,
    }), 200


@api_bp.delete("/products/<int:product_id>")
@jwt_required
def delete_product(product_id: int):
    product = db.session.get(Product, product_id)
    if product is None:
        return jsonify({"error": "not_found"}), 404

    db.session.delete(product)
    db.session.commit()
    return "", 204
